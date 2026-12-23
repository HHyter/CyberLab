#!/usr/bin/env bash
set -Eeuo pipefail

die() {
    printf 'CERTIFICATE REPAIR FAILED: %s\n' "$1" >&2
    exit 1
}

[[ "$(id -u)" -eq 0 ]] || die 'root is required.'
[[ "$#" -eq 2 ]] || die 'usage: repair-wazuh-manager-ca.sh <manager-ip> <ssh-user>'
MANAGER_IP=$1
SSH_USER=$2
[[ "$MANAGER_IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || die 'manager address is not IPv4.'
[[ "$SSH_USER" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,31}$ ]] || die 'SSH user is invalid.'

CA_DIR=/etc/cyberlab/wazuh-api-ca
CA_KEY="$CA_DIR/ca.key"
CA_CERT="$CA_DIR/ca.crt"
SSL_DIR=/var/ossec/api/configuration/ssl
SERVER_KEY="$SSL_DIR/server.key"
SERVER_CERT="$SSL_DIR/server.crt"
HOME_CA=/home/$SSH_USER/cyberlab-wazuh-manager-api-ca.crt

[[ "$(dpkg-query -W -f='${Version}' wazuh-manager 2>/dev/null || true)" == 4.14.11-1 ]] || die 'the expected Wazuh Manager package is not installed.'
[[ -f "$CA_KEY" && -f "$CA_CERT" && -f "$SERVER_KEY" && -f "$SERVER_CERT" ]] || die 'existing certificate material is incomplete.'
[[ -f "$HOME_CA" ]] || die 'the owner-readable CA certificate copy is missing.'
[[ -n "$(getent passwd "$SSH_USER")" ]] || die 'the SSH account is unavailable.'
[[ -x /var/ossec/bin/wazuh-control ]] || die 'the Wazuh Manager control tool is unavailable.'
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager must be active before certificate rotation.'
systemctl is-active --quiet cyberlab-wazuh-api-gateway.service || die 'the CyberLab API gateway must be active before certificate rotation.'
ip -o -4 address show | awk '{print $4}' | cut -d/ -f1 | grep -Fxq "$MANAGER_IP" || die 'manager address is not assigned on this guest.'

WORK=$(mktemp -d "$CA_DIR/.repair.XXXXXXXX")
chmod 0700 "$WORK"
BACKUP_DIR="/var/backups/cyberlab-wazuh/ca-repair-$(date -u +%Y%m%dT%H%M%SZ)-$$"
BACKUP_READY=0
COMMIT_STARTED=0

finish() {
    status=$?
    trap - EXIT
    if (( status != 0 && BACKUP_READY == 1 && COMMIT_STARTED == 1 )); then
        printf 'RESTORING_PREVIOUS_CERTIFICATES\n' >&2
        install -o root -g root -m 0644 "$BACKUP_DIR/ca.crt" "$CA_CERT" || true
        install -o root -g wazuh -m 0644 "$BACKUP_DIR/server.crt" "$SERVER_CERT" || true
        install -o "$SSH_USER" -g "$(id -gn "$SSH_USER")" -m 0644 "$BACKUP_DIR/home-ca.crt" "$HOME_CA" || true
        systemctl restart wazuh-manager || true
        systemctl restart cyberlab-wazuh-api-gateway.service || true
        printf 'CERTIFICATE_ROLLBACK_ATTEMPTED backup=%s\n' "$BACKUP_DIR" >&2
    fi
    rm -rf -- "$WORK"
    exit "$status"
}
trap finish EXIT

for tool in openssl curl cmp install; do
    command -v "$tool" >/dev/null 2>&1 || die "required tool is missing: $tool"
done

# Prove each existing certificate matches its private key before rotating certs.
openssl x509 -pubkey -noout -in "$CA_CERT" > "$WORK/current-ca-cert.pub"
openssl pkey -pubout -in "$CA_KEY" > "$WORK/current-ca-key.pub"
cmp -s "$WORK/current-ca-cert.pub" "$WORK/current-ca-key.pub" || die 'the current CA certificate and private key do not match.'
openssl x509 -pubkey -noout -in "$SERVER_CERT" > "$WORK/current-server-cert.pub"
openssl pkey -pubout -in "$SERVER_KEY" > "$WORK/current-server-key.pub"
cmp -s "$WORK/current-server-cert.pub" "$WORK/current-server-key.pub" || die 'the current API certificate and private key do not match.'

# Reissue certificates using the existing private keys. Only public certificate
# files change; the backup allows rollback if either service fails after restart.
openssl req -x509 -new -key "$CA_KEY" -sha256 -days 3650 \
    -subj '/CN=CyberLab local Wazuh API CA' \
    -addext 'basicConstraints=critical,CA:TRUE' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' \
    -addext 'subjectKeyIdentifier=hash' \
    -out "$WORK/ca.crt" >/dev/null 2>&1
openssl req -new -key "$SERVER_KEY" -sha256 \
    -subj "/CN=$MANAGER_IP" -out "$WORK/server.csr" >/dev/null 2>&1
cat > "$WORK/server.ext" <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:$MANAGER_IP,IP:127.0.0.1
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF
openssl x509 -req -sha256 -days 397 -in "$WORK/server.csr" \
    -CA "$WORK/ca.crt" -CAkey "$CA_KEY" -CAserial "$WORK/ca.srl" -CAcreateserial \
    -extfile "$WORK/server.ext" -out "$WORK/server.crt" >/dev/null 2>&1
openssl verify -CAfile "$WORK/ca.crt" "$WORK/server.crt" >/dev/null || die 'new API certificate chain did not verify.'
openssl x509 -in "$WORK/ca.crt" -noout -ext basicConstraints | grep -Fq 'CA:TRUE' || die 'new CA certificate is missing CA constraints.'
openssl x509 -in "$WORK/ca.crt" -noout -ext keyUsage | grep -Fq 'Certificate Sign' || die 'new CA certificate is missing certificate-signing usage.'
openssl x509 -in "$WORK/server.crt" -noout -ext subjectAltName | grep -Fq "IP Address:$MANAGER_IP" || die 'new API certificate is missing the manager IP SAN.'
openssl x509 -pubkey -noout -in "$WORK/server.crt" > "$WORK/new-server-cert.pub"
openssl pkey -pubout -in "$SERVER_KEY" > "$WORK/new-server-key.pub"
cmp -s "$WORK/new-server-cert.pub" "$WORK/new-server-key.pub" || die 'new API certificate does not match the existing server key.'

install -d -o root -g root -m 0700 "$BACKUP_DIR"
cp -p "$CA_CERT" "$BACKUP_DIR/ca.crt"
cp -p "$SERVER_CERT" "$BACKUP_DIR/server.crt"
cp -p "$HOME_CA" "$BACKUP_DIR/home-ca.crt"
BACKUP_READY=1

COMMIT_STARTED=1
install -o root -g root -m 0644 "$WORK/ca.crt" "$CA_CERT"
install -o root -g wazuh -m 0644 "$WORK/server.crt" "$SERVER_CERT"
install -o "$SSH_USER" -g "$(id -gn "$SSH_USER")" -m 0644 "$WORK/ca.crt" "$HOME_CA"

systemctl restart wazuh-manager
for _ in $(seq 1 30); do
    systemctl is-active --quiet wazuh-manager && break
    sleep 2
done
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager failed to restart with the new certificate.'
systemctl restart cyberlab-wazuh-api-gateway.service
for _ in $(seq 1 30); do
    systemctl is-active --quiet cyberlab-wazuh-api-gateway.service && ss -lntH | grep -Fq "$MANAGER_IP:55000" && break
    sleep 1
done
systemctl is-active --quiet cyberlab-wazuh-api-gateway.service || die 'API gateway failed to restart with the new certificate.'
ss -lntH | grep -Fq "$MANAGER_IP:55000" || die 'API gateway did not bind after restart.'

API_CODE=$(curl --silent --show-error --connect-timeout 3 --max-time 8 \
    --cacert "$CA_CERT" --output /dev/null --write-out '%{http_code}' \
    'https://127.0.0.1:55001/manager/info' 2>/dev/null || true)
[[ "$API_CODE" == 401 ]] || die 'TLS verification against the renewed CA did not reach the loopback API.'
printf 'CA_REPAIR_PASS manager=4.14.11-1 api_tls_status=%s ca_fingerprint=' "$API_CODE"
openssl x509 -in "$CA_CERT" -noout -fingerprint -sha256 | cut -d= -f2
printf 'backup=%s\n' "$BACKUP_DIR"
COMMIT_STARTED=0
