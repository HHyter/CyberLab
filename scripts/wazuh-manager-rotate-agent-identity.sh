#!/usr/bin/env bash
set -Eeuo pipefail

readonly CONFIG='/var/ossec/etc/ossec.conf'
readonly CERT='/var/ossec/etc/sslmanager.cert'
readonly KEY='/var/ossec/etc/sslmanager.key'

die() {
    printf 'WAZUH CERTIFICATE ROTATION FAILED: %s\n' "$1" >&2
    exit 1
}

generate_bundle() {
    local output_dir=$1 manager_ip=$2
    openssl req -x509 -newkey rsa:2048 -nodes -sha256 -days 397 \
        -subj "/C=US/ST=California/CN=$manager_ip" \
        -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' \
        -addext 'keyUsage=critical,digitalSignature,keyEncipherment,keyCertSign,cRLSign' \
        -addext 'extendedKeyUsage=serverAuth' \
        -addext "subjectAltName=IP:$manager_ip" \
        -addext 'subjectKeyIdentifier=hash' \
        -keyout "$output_dir/sslmanager.key" \
        -out "$output_dir/sslmanager.cert" >/dev/null 2>&1
}

verify_bundle() {
    local output_dir=$1 manager_ip=$2
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -checkip "$manager_ip" >/dev/null 2>&1 ||
        die 'the generated certificate does not validate for the Manager IP.'
    openssl verify -CAfile "$output_dir/sslmanager.cert" "$output_dir/sslmanager.cert" >/dev/null 2>&1 ||
        die 'the generated certificate is not a valid self-signed trust anchor.'
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -ext basicConstraints |
        grep -F 'CA:TRUE' >/dev/null || die 'the generated certificate is missing CA constraints.'
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -ext extendedKeyUsage |
        grep -F 'TLS Web Server Authentication' >/dev/null || die 'the generated certificate is not valid for server authentication.'
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -ext subjectAltName |
        grep -F "IP Address:$manager_ip" >/dev/null || die 'the generated certificate is missing the Manager IP SAN.'
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -subject -nameopt RFC2253 |
        grep -F "CN=$manager_ip" >/dev/null || die 'the generated certificate CN does not match the Manager IP.'
    openssl x509 -in "$output_dir/sslmanager.cert" -noout -checkend 86400 >/dev/null 2>&1 ||
        die 'the generated certificate expires within 24 hours.'
    openssl x509 -pubkey -noout -in "$output_dir/sslmanager.cert" > "$output_dir/cert.pub"
    openssl pkey -pubout -in "$output_dir/sslmanager.key" > "$output_dir/key.pub" 2>/dev/null
    cmp -s "$output_dir/cert.pub" "$output_dir/key.pub" || die 'the generated certificate and private key do not match.'
}

if [[ "${1:-}" == '--self-test' && "$#" -eq 1 ]]; then
    readonly MANAGER_IP='192.0.2.10'
    command -v openssl >/dev/null 2>&1 || die 'OpenSSL is unavailable.'
    TEST_DIR=$(mktemp -d)
    trap 'rm -rf -- "$TEST_DIR"' EXIT
    generate_bundle "$TEST_DIR" "$MANAGER_IP"
    verify_bundle "$TEST_DIR" "$MANAGER_IP"
    printf 'PASS: temporary self-signed Manager certificate has matching CN/SAN, CA/server usage, valid key and verified IP identity. No service or host configuration was changed.\n'
    exit 0
fi

[[ "$#" -eq 3 && "$1" == '--apply' ]] || die 'usage: script --apply <manager-ip> <expected-current-certificate-sha256>.'
MANAGER_IP=$2
EXPECTED_OLD_SHA256=${3^^}
[[ "$MANAGER_IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || die 'Manager address must be IPv4.'
[[ "$EXPECTED_OLD_SHA256" =~ ^[A-F0-9]{64}$ ]] || die 'the expected current certificate fingerprint must be 64 hexadecimal characters.'
readonly MANAGER_IP EXPECTED_OLD_SHA256
[[ "$EUID" -eq 0 ]] || die 'run with sudo from the Ubuntu guest.'
for tool in openssl install cmp systemctl timeout ss sha256sum stat; do
    command -v "$tool" >/dev/null 2>&1 || die "required tool is unavailable: $tool."
done

VERSION=$(dpkg-query -W --showformat='${Version}' wazuh-manager 2>/dev/null || true)
[[ "$VERSION" == 4.14.11-1* ]] || die 'the installed Manager is not the reviewed Wazuh 4.14.11-1 build.'
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager is not active; refusing rotation.'
[[ -f "$CONFIG" && ! -L "$CONFIG" && -f "$CERT" && ! -L "$CERT" && -f "$KEY" && ! -L "$KEY" ]] ||
    die 'expected regular Manager config, certificate and key files are not present.'
ip -o -4 addr show | grep -F "inet $MANAGER_IP/" >/dev/null || die 'the approved Manager IP is not assigned to a guest interface.'
grep -Eq '<ssl_manager_cert>[[:space:]]*etc/sslmanager\.cert[[:space:]]*</ssl_manager_cert>' "$CONFIG" ||
    die 'Manager configuration does not reference the expected certificate path.'
grep -Eq '<ssl_manager_key>[[:space:]]*etc/sslmanager\.key[[:space:]]*</ssl_manager_key>' "$CONFIG" ||
    die 'Manager configuration does not reference the expected private-key path.'

OLD_SHA256=$(openssl x509 -in "$CERT" -noout -fingerprint -sha256 | sed 's/^[^=]*=//;s/://g' | tr '[:lower:]' '[:upper:]')
[[ "$OLD_SHA256" == "$EXPECTED_OLD_SHA256" ]] || die 'current Manager certificate fingerprint differs from the reviewed baseline.'
WORK=$(mktemp -d /var/tmp/cyberlab-wazuh-manager-cert.XXXXXX)
chmod 0700 "$WORK"
BACKUP_DIR="/var/backups/cyberlab-wazuh/manager-agent-certificate-$(date -u +%Y%m%dT%H%M%SZ)-$$"
install -d -o root -g root -m 0700 "$BACKUP_DIR"
cp -a -- "$CONFIG" "$CERT" "$KEY" "$BACKUP_DIR/"
printf 'version=%s\nmanager_ip=%s\nold_certificate_sha256=%s\n' "$VERSION" "$MANAGER_IP" "$OLD_SHA256" > "$BACKUP_DIR/metadata.txt"
chmod 0600 "$BACKUP_DIR/metadata.txt"
BACKUP_READY=1
REPLACED=0
RESTART_ATTEMPTED=0
CERT_NEXT="${CERT}.cyberlab-new.$$"
KEY_NEXT="${KEY}.cyberlab-new.$$"

rollback() {
    local result=$?
    if [[ "$result" -ne 0 && "$BACKUP_READY" -eq 1 && "$REPLACED" -eq 1 ]]; then
        printf 'Attempting exact certificate/key/config rollback from %s\n' "$BACKUP_DIR" >&2
        cp -a -- "$BACKUP_DIR/sslmanager.cert" "$CERT" || true
        cp -a -- "$BACKUP_DIR/sslmanager.key" "$KEY" || true
        cp -a -- "$BACKUP_DIR/ossec.conf" "$CONFIG" || true
        if [[ "$RESTART_ATTEMPTED" -eq 1 ]]; then
            timeout 120s systemctl restart wazuh-manager >/dev/null 2>&1 || true
        fi
        printf 'Scoped rollback attempted; verify wazuh-manager state before another attempt.\n' >&2
    fi
    rm -f -- "$CERT_NEXT" "$KEY_NEXT"
    rm -rf -- "$WORK"
    return "$result"
}
trap rollback EXIT

openssl x509 -pubkey -noout -in "$CERT" > "$WORK/current-cert.pub"
openssl pkey -pubout -in "$KEY" > "$WORK/current-key.pub" 2>/dev/null
cmp -s "$WORK/current-cert.pub" "$WORK/current-key.pub" || die 'the existing Manager certificate and key do not match; no live files were changed.'

if ! /var/ossec/bin/wazuh-authd -t > "$BACKUP_DIR/authd-validation.log" 2>&1; then
    chmod 0600 "$BACKUP_DIR/authd-validation.log"
    die "current Wazuh authentication configuration is invalid; root-only output saved at $BACKUP_DIR/authd-validation.log."
fi
chmod 0600 "$BACKUP_DIR/authd-validation.log"

generate_bundle "$WORK" "$MANAGER_IP"
verify_bundle "$WORK" "$MANAGER_IP"
NEW_SHA256=$(openssl x509 -in "$WORK/sslmanager.cert" -noout -fingerprint -sha256 | sed 's/^[^=]*=//;s/://g' | tr '[:lower:]' '[:upper:]')

CERT_OWNER=$(stat -c '%U' "$CERT")
CERT_GROUP=$(stat -c '%G' "$CERT")
CERT_MODE=$(stat -c '%a' "$CERT")
KEY_OWNER=$(stat -c '%U' "$KEY")
KEY_GROUP=$(stat -c '%G' "$KEY")
KEY_MODE=$(stat -c '%a' "$KEY")
install -o "$CERT_OWNER" -g "$CERT_GROUP" -m "$CERT_MODE" "$WORK/sslmanager.cert" "$CERT_NEXT"
install -o "$KEY_OWNER" -g "$KEY_GROUP" -m "$KEY_MODE" "$WORK/sslmanager.key" "$KEY_NEXT"
mv -f -- "$CERT_NEXT" "$CERT"
REPLACED=1
mv -f -- "$KEY_NEXT" "$KEY"

if ! /var/ossec/bin/wazuh-authd -t > "$BACKUP_DIR/new-authd-validation.log" 2>&1; then
    chmod 0600 "$BACKUP_DIR/new-authd-validation.log"
    die "Wazuh rejected the rotated identity; root-only output saved at $BACKUP_DIR/new-authd-validation.log."
fi
chmod 0600 "$BACKUP_DIR/new-authd-validation.log"
RESTART_ATTEMPTED=1
timeout 120s systemctl restart wazuh-manager || die 'Wazuh Manager did not restart cleanly.'
for _ in $(seq 1 45); do
    systemctl is-active --quiet wazuh-manager && ss -lntH | awk '{print $4}' | grep -Fx "$MANAGER_IP:1514" >/dev/null && break
    sleep 1
done
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager did not return to active state.'
ss -lntH | awk '{print $4}' | grep -Fx "$MANAGER_IP:1514" >/dev/null || die 'the host-only Agent listener TCP/1514 did not return.'
ss -lntH | awk '{print $4}' | grep -E '(^|:)1515$' >/dev/null || die 'the enrollment listener TCP/1515 did not return.'

timeout 15s openssl s_client -connect "$MANAGER_IP:1515" -CAfile "$CERT" -verify_ip "$MANAGER_IP" -verify_return_error -brief </dev/null >/dev/null 2>&1 ||
    die 'the live enrollment listener failed TLS identity validation for the approved Manager IP.'

REPLACED=0
printf 'WAZUH_MANAGER_AGENT_CERTIFICATE_READY version=%s manager_endpoint=verified cn_san_ip_match=true tls_verify_ip=PASS certificate_sha256=%s service=active backup=%s\n' \
    "$VERSION" "$NEW_SHA256" "$BACKUP_DIR"
