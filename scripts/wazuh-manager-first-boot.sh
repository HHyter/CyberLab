#!/usr/bin/env bash
set -Eeuo pipefail

die() {
    printf 'PRECHECK/SETUP FAILED: %s\n' "$1" >&2
    exit 1
}

[[ "$(id -u)" -eq 0 ]] || die 'root is required.'
[[ "$#" -eq 9 ]] || die 'unexpected argument count.'

PACKAGE=$1
HELPER=$2
GATEWAY=$3
MANAGER_IP=$4
HOST_ONLY_INTERFACE=$5
HOST_SOURCE=$6
EXPECTED_SHA256=${7^^}
SSH_USER=$8
SFTP_PUBLIC_KEY_FILE=$9

[[ "$PACKAGE" =~ ^/tmp/cyberlab-wazuh-manager-[a-f0-9]{32}/wazuh-manager-4\.14\.11-1_amd64\.deb$ ]] || die 'package staging path is outside the expected temporary directory.'
[[ "$HELPER" =~ ^/tmp/cyberlab-wazuh-manager-[a-f0-9]{32}/wazuh-manager-configure\.py$ ]] || die 'configuration helper path is outside the expected temporary directory.'
[[ "$GATEWAY" =~ ^/tmp/cyberlab-wazuh-manager-[a-f0-9]{32}/wazuh-api-readonly-gateway\.py$ ]] || die 'API gateway path is outside the expected temporary directory.'
[[ "$SFTP_PUBLIC_KEY_FILE" =~ ^/tmp/cyberlab-wazuh-manager-[a-f0-9]{32}/cyberlab-wazuh-alert-reader\.pub$ ]] || die 'SFTP public key path is outside the expected temporary directory.'
[[ "$(dirname "$PACKAGE")" == "$(dirname "$HELPER")" && "$(dirname "$PACKAGE")" == "$(dirname "$GATEWAY")" && "$(dirname "$PACKAGE")" == "$(dirname "$SFTP_PUBLIC_KEY_FILE")" && -f "$HELPER" && -f "$GATEWAY" && -f "$SFTP_PUBLIC_KEY_FILE" ]] || die 'configuration helper, API gateway, or SFTP public key is not in the private package staging directory.'
STAGING_DIR=$(dirname "$PACKAGE")
[[ -d "$STAGING_DIR" && ! -L "$STAGING_DIR" ]] || die 'private package staging directory is missing or unsafe.'
cleanup_staging() {
    rm -rf -- "$STAGING_DIR"
}
trap cleanup_staging EXIT
[[ "$MANAGER_IP" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || die 'manager address is not IPv4.'
[[ "$HOST_SOURCE" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]] || die 'host source is not IPv4.'
[[ "$HOST_ONLY_INTERFACE" =~ ^[A-Za-z0-9_.-]{1,15}$ ]] || die 'host-only interface name is invalid.'
[[ "$SSH_USER" =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,31}$ ]] || die 'guest account is invalid.'
[[ "$EXPECTED_SHA256" =~ ^[0-9A-F]{64}$ ]] || die 'package hash is invalid.'

if [[ ! -r /etc/os-release ]]; then die 'OS metadata is unavailable.'; fi
# shellcheck disable=SC1091
source /etc/os-release
[[ "${ID:-}" == ubuntu && "${VERSION_ID:-}" == 24.04 ]] || die 'guest is not Ubuntu 24.04.'
[[ "$(dpkg --print-architecture)" == amd64 ]] || die 'guest architecture is not amd64.'
[[ -d "/sys/class/net/$HOST_ONLY_INTERFACE" ]] || die 'expected host-only interface is missing.'
ip -o -4 address show dev "$HOST_ONLY_INTERFACE" | awk '{print $4}' | cut -d/ -f1 | grep -Fxq "$MANAGER_IP" || die 'manager address is not assigned to the host-only interface.'
ROUTE=$(ip -4 route get "$HOST_SOURCE" 2>/dev/null | head -n 1)
[[ "$ROUTE" == *" dev $HOST_ONLY_INTERFACE "* ]] || die 'Windows host address does not route through the expected host-only interface.'
DEFAULT_INTERFACE=$(ip -4 route show default | awk 'NR == 1 {print $5}')
[[ -n "$DEFAULT_INTERFACE" && "$DEFAULT_INTERFACE" != "$HOST_ONLY_INTERFACE" ]] || die 'host-only interface unexpectedly owns the default route.'

AVAILABLE_BYTES=$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')
[[ "$AVAILABLE_BYTES" =~ ^[0-9]+$ ]] || die 'root filesystem free space could not be measured.'
(( AVAILABLE_BYTES >= 20 * 1024 * 1024 * 1024 )) || die 'root filesystem has less than 20 GiB free before Manager installation.'

PACKAGE_NAME=$(dpkg-deb -f "$PACKAGE" Package)
PACKAGE_VERSION=$(dpkg-deb -f "$PACKAGE" Version)
PACKAGE_ARCH=$(dpkg-deb -f "$PACKAGE" Architecture)
[[ "$PACKAGE_NAME" == wazuh-manager && "$PACKAGE_VERSION" == 4.14.11-1 && "$PACKAGE_ARCH" == amd64 ]] || die 'package control metadata is not the approved Manager artifact.'
ACTUAL_SHA256=$(sha256sum "$PACKAGE" | awk '{print toupper($1)}')
[[ "$ACTUAL_SHA256" == "$EXPECTED_SHA256" ]] || die 'package digest does not match the verified official artifact.'

if dpkg-query -W -f='${db:Status-Status} ${Version}\n' wazuh-agent 2>/dev/null | grep -q '^installed '; then
    die 'a Wazuh Agent package is already installed; Manager/Agent packages conflict.'
fi
if dpkg-query -W -f='${db:Status-Status} ${Version}\n' wazuh-manager 2>/dev/null | grep -q '^installed '; then
    die 'Wazuh Manager is already installed; refusing an unreviewed upgrade or reinstall.'
fi
[[ ! -e /var/ossec ]] || die '/var/ossec already exists; refusing to overwrite any existing Wazuh data.'
! systemctl is-active --quiet wazuh-manager 2>/dev/null || die 'Wazuh Manager is already running.'
if id cyberlab-wazuh-gateway >/dev/null 2>&1 || [[ -e /opt/cyberlab-wazuh ]] || [[ -e /etc/systemd/system/cyberlab-wazuh-api-gateway.service ]]; then
    die 'pre-existing CyberLab gateway artifacts were found; refusing to overwrite them.'
fi
SFTP_USER=cyberlab-wazuh-sftp
SFTP_CHROOT=/var/lib/cyberlab-wazuh-sftp
SFTP_ALERTS_TARGET="$SFTP_CHROOT/var/ossec/logs/alerts"
SFTP_AUTH_FILE="/etc/ssh/authorized_keys/$SFTP_USER"
SFTP_SSHD_DROPIN=/etc/ssh/sshd_config.d/60-cyberlab-wazuh-sftp.conf
command -v systemd-escape >/dev/null 2>&1 || die 'systemd-escape is unavailable; refusing an unverified SFTP mount unit.'
SFTP_MOUNT_UNIT=$(systemd-escape --path --suffix=mount "$SFTP_ALERTS_TARGET")
SFTP_MOUNT_UNIT_PATH="/etc/systemd/system/$SFTP_MOUNT_UNIT"
if id "$SFTP_USER" >/dev/null 2>&1 || [[ -e "$SFTP_CHROOT" || -e "$SFTP_AUTH_FILE" || -e "$SFTP_SSHD_DROPIN" || -e "$SFTP_MOUNT_UNIT_PATH" ]]; then
    die 'pre-existing SFTP reader artifacts were found; refusing to overwrite them.'
fi
command -v /usr/sbin/sshd >/dev/null 2>&1 || die 'OpenSSH server is unavailable; refusing an unverified SFTP setup.'
systemctl is-active --quiet ssh || die 'the existing OpenSSH service is not active; refusing SFTP configuration.'
grep -Eq '^[[:space:]]*Include[[:space:]]+/etc/ssh/sshd_config\.d/\*\.conf([[:space:]]|$)' /etc/ssh/sshd_config || die 'the expected OpenSSH drop-in include is missing.'
read -r SFTP_KEY_TYPE SFTP_KEY_BLOB SFTP_KEY_COMMENT < "$SFTP_PUBLIC_KEY_FILE"
SFTP_KEY_COMMENT=${SFTP_KEY_COMMENT%$'\r'}
[[ "$SFTP_KEY_TYPE" == ssh-ed25519 && "$SFTP_KEY_BLOB" =~ ^[A-Za-z0-9+/]+={0,2}$ && "$SFTP_KEY_COMMENT" == 'CyberLab Wazuh alerts reader' ]] || die 'the transferred SFTP public key does not match the reviewed format.'
ssh-keygen -lf "$SFTP_PUBLIC_KEY_FILE" >/dev/null 2>&1 || die 'the transferred SFTP public key could not be parsed.'
if ss -lntH | awk '{print $4}' | grep -Eq ':(1514|1515|55000|55001)$'; then
    die 'a required Wazuh listener port is already occupied; no service or firewall changes were made.'
fi

command -v ufw >/dev/null 2>&1 || die 'UFW is unavailable; refusing to start network services without a guest firewall.'
UFW_STATUS=$(ufw status 2>&1)
[[ "$UFW_STATUS" == *'Status: inactive'* ]] || die 'UFW is not in the expected inactive baseline; preserve and review the existing policy.'
UFW_ADDED=$(ufw show added 2>&1)
if printf '%s\n' "$UFW_ADDED" | grep -Eq '^[[:space:]]*ufw[[:space:]]+(allow|deny|reject|limit|route)[[:space:]]'; then
    die 'pre-existing UFW rules were found; refusing to replace or broaden policy.'
fi

if [[ -e /usr/sbin/policy-rc.d ]]; then
    die 'a local policy-rc.d exists; refusing to override service-start policy during package install.'
fi

BACKUP_DIR="/var/backups/cyberlab-wazuh/$(date -u +%Y%m%dT%H%M%SZ)"
install -d -m 0700 "$BACKUP_DIR"

# Install exact host-only firewall rules before making the service available.
ufw --force default deny incoming
ufw --force default allow outgoing
# Keep the manager-only bootstrap closed to Agent traffic until a separate
# endpoint has been selected, verified, and explicitly approved.
for PORT in 22 55000; do
    ufw allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port "$PORT" proto tcp comment "CyberLab Wazuh $PORT"
done
ufw --force enable
ufw status verbose | grep -q '^Status: active' || die 'UFW did not become active.'

# Prevent package hooks from starting the unconfigured service.
cat > /usr/sbin/policy-rc.d <<'POLICY'
#!/bin/sh
exit 101
POLICY
chmod 0755 /usr/sbin/policy-rc.d
cleanup_policy() {
    if [[ -f /usr/sbin/policy-rc.d ]] && grep -qx 'exit 101' /usr/sbin/policy-rc.d; then
        rm -f -- /usr/sbin/policy-rc.d
    fi
}
cleanup_package_install() {
    cleanup_policy
    cleanup_staging
}
trap cleanup_package_install EXIT

DEBIAN_FRONTEND=noninteractive apt-get install -y "$PACKAGE"
cleanup_policy
trap cleanup_staging EXIT

if systemctl is-active --quiet wazuh-manager 2>/dev/null; then
    systemctl stop wazuh-manager
    die 'package hooks unexpectedly started Wazuh Manager; it was stopped before configuration.'
fi

[[ -x /var/ossec/bin/wazuh-control ]] || die 'the installed package does not expose the expected Wazuh 4.x manager control tool.'
[[ -f /var/ossec/etc/ossec.conf && -f /var/ossec/api/configuration/api.yaml ]] || die 'expected Wazuh 4.x configuration paths are missing.'
command -v openssl >/dev/null 2>&1 || DEBIAN_FRONTEND=noninteractive apt-get install -y openssl

cp -a /var/ossec/etc/ossec.conf "$BACKUP_DIR/ossec.conf.package-default"
cp -a /var/ossec/api/configuration/api.yaml "$BACKUP_DIR/api.yaml.package-default"
python3 "$HELPER" --manager-ip "$MANAGER_IP" /var/ossec/etc/ossec.conf /var/ossec/api/configuration/api.yaml

SSL_DIR=/var/ossec/api/configuration/ssl
[[ -d "$SSL_DIR" ]] || die 'Wazuh API SSL directory is missing.'
install -d -m 0700 /etc/cyberlab/wazuh-api-ca
CA_KEY=/etc/cyberlab/wazuh-api-ca/ca.key
CA_CERT=/etc/cyberlab/wazuh-api-ca/ca.crt
SERVER_KEY="$SSL_DIR/server.key"
SERVER_CERT="$SSL_DIR/server.crt"
if [[ -e "$CA_KEY" || -e "$CA_CERT" || -e "$SERVER_KEY" || -e "$SERVER_CERT" ]]; then
    die 'API certificate material already exists; refusing to rotate or overwrite it automatically.'
fi

openssl req -x509 -newkey rsa:3072 -sha256 -nodes -days 3650 \
    -subj '/CN=CyberLab local Wazuh API CA' \
    -addext 'basicConstraints=critical,CA:TRUE' \
    -addext 'keyUsage=critical,keyCertSign,cRLSign' \
    -addext 'subjectKeyIdentifier=hash' \
    -keyout "$CA_KEY" -out "$CA_CERT" >/dev/null 2>&1
openssl req -new -newkey rsa:2048 -sha256 -nodes \
    -subj "/CN=$MANAGER_IP" -keyout "$SERVER_KEY" -out "$BACKUP_DIR/api-server.csr" >/dev/null 2>&1
cat > "$BACKUP_DIR/api-server.ext" <<EOF
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=IP:$MANAGER_IP,IP:127.0.0.1
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid,issuer
EOF
openssl x509 -req -sha256 -days 397 -in "$BACKUP_DIR/api-server.csr" \
    -CA "$CA_CERT" -CAkey "$CA_KEY" -CAcreateserial -extfile "$BACKUP_DIR/api-server.ext" \
    -out "$SERVER_CERT" >/dev/null 2>&1
chown root:wazuh "$SERVER_KEY" "$SERVER_CERT"
chmod 0640 "$SERVER_KEY"
chmod 0644 "$SERVER_CERT" "$CA_CERT"
chmod 0600 "$CA_KEY"

# Keep only the public trust anchor in the SSH user's home for secure transfer.
SSH_HOME=$(getent passwd "$SSH_USER" | cut -d: -f6)
[[ -n "$SSH_HOME" && -d "$SSH_HOME" ]] || die 'SSH account home directory could not be verified.'

install -o "$SSH_USER" -g "$(id -gn "$SSH_USER")" -m 0644 "$CA_CERT" "$SSH_HOME/cyberlab-wazuh-manager-api-ca.crt"

getent group wazuh >/dev/null || die 'the expected Wazuh service group is missing.'
if ! id cyberlab-wazuh-gateway >/dev/null 2>&1; then
    useradd --system --user-group --no-create-home --shell /usr/sbin/nologin --groups wazuh cyberlab-wazuh-gateway
fi
install -d -o root -g root -m 0755 /opt/cyberlab-wazuh
install -o root -g root -m 0755 "$GATEWAY" /opt/cyberlab-wazuh/api-readonly-gateway.py
cat > /etc/systemd/system/cyberlab-wazuh-api-gateway.service <<EOF
[Unit]
Description=CyberLab Wazuh read-only API gateway
After=network-online.target wazuh-manager.service
Requires=wazuh-manager.service
PartOf=wazuh-manager.service

[Service]
Type=simple
User=cyberlab-wazuh-gateway
Group=cyberlab-wazuh-gateway
SupplementaryGroups=wazuh
UMask=0077
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=PYTHONNOUSERSITE=1
ExecStart=/usr/bin/python3 /opt/cyberlab-wazuh/api-readonly-gateway.py --bind-ip $MANAGER_IP --allowed-peer $HOST_SOURCE --certificate $SERVER_CERT --private-key $SERVER_KEY --ca-certificate $CA_CERT
Restart=on-failure
RestartSec=3
NoNewPrivileges=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectSystem=strict
ProtectHome=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
ProtectProc=invisible
ProcSubset=pid
LockPersonality=yes
MemoryDenyWriteExecute=yes
RestrictSUIDSGID=yes
RestrictAddressFamilies=AF_INET
SystemCallArchitectures=native
CapabilityBoundingSet=
AmbientCapabilities=

[Install]
WantedBy=multi-user.target
EOF
chmod 0644 /etc/systemd/system/cyberlab-wazuh-api-gateway.service

# Expose only the Wazuh alerts directory through a root-owned SFTP jail.
# A read-only bind mount keeps the Collector's approved 4.x path unchanged.
getent passwd wazuh >/dev/null || die 'the verified Wazuh service account is missing.'
install -d -o wazuh -g wazuh -m 0750 /var/ossec/logs/alerts
useradd --system --no-create-home --home-dir / --shell /usr/sbin/nologin --groups wazuh "$SFTP_USER"
install -d -o root -g root -m 0755 /etc/ssh/authorized_keys
install -d -o root -g root -m 0755 \
    "$SFTP_CHROOT" "$SFTP_CHROOT/var" "$SFTP_CHROOT/var/ossec" \
    "$SFTP_CHROOT/var/ossec/logs" "$SFTP_ALERTS_TARGET"
printf 'from="%s",restrict,command="internal-sftp -R -d /var/ossec/logs/alerts" %s %s %s\n' \
    "$HOST_SOURCE" "$SFTP_KEY_TYPE" "$SFTP_KEY_BLOB" "$SFTP_KEY_COMMENT" > "$SFTP_AUTH_FILE"
chown root:root "$SFTP_AUTH_FILE"
# This file contains only a public key. Keep it root-owned and immutable to
# the service account while allowing sshd's auth worker to read it.
chmod 0644 "$SFTP_AUTH_FILE"
cat > "$SFTP_SSHD_DROPIN" <<EOF
Match User $SFTP_USER
    ChrootDirectory $SFTP_CHROOT
    ForceCommand internal-sftp -R -d /var/ossec/logs/alerts
    AuthorizedKeysFile /etc/ssh/authorized_keys/%u
    AuthenticationMethods publickey
    PasswordAuthentication no
    PubkeyAuthentication yes
    AllowTcpForwarding no
    AllowAgentForwarding no
    PermitTTY no
    X11Forwarding no
    PermitTunnel no
    PermitUserRC no
Match all
EOF
chmod 0644 "$SFTP_SSHD_DROPIN"
if ! /usr/sbin/sshd -t; then
    rm -f -- "$SFTP_SSHD_DROPIN"
    die 'OpenSSH rejected the new SFTP-only match block; the invalid drop-in was removed and sshd was not reloaded.'
fi
SFTP_EFFECTIVE=$(/usr/sbin/sshd -T -C "user=$SFTP_USER,host=localhost,addr=$HOST_SOURCE")
for REQUIRED_SETTING in \
    "chrootdirectory $SFTP_CHROOT" \
    'forcecommand internal-sftp -R -d /var/ossec/logs/alerts' \
    'authenticationmethods publickey' \
    'passwordauthentication no' \
    'allowtcpforwarding no' \
    'allowagentforwarding no' \
    'permittty no' \
    'x11forwarding no' \
    'permittunnel no'; do
    printf '%s\n' "$SFTP_EFFECTIVE" | grep -Fxiq "$REQUIRED_SETTING" || die "OpenSSH effective SFTP setting is missing: $REQUIRED_SETTING"
done

cat > "$SFTP_MOUNT_UNIT_PATH" <<EOF
[Unit]
Description=Read-only Wazuh alerts directory for CyberLab SFTP
DefaultDependencies=no
Requires=wazuh-manager.service
After=local-fs.target wazuh-manager.service
Before=umount.target ssh.service
Conflicts=umount.target

[Mount]
What=/var/ossec/logs/alerts
Where=$SFTP_ALERTS_TARGET
Type=none
Options=bind,ro

[Install]
WantedBy=multi-user.target
EOF
chmod 0644 "$SFTP_MOUNT_UNIT_PATH"
systemctl daemon-reload
systemctl enable "$SFTP_MOUNT_UNIT"

for TOOL in wazuh-analysisd wazuh-remoted wazuh-modulesd wazuh-apid; do
    [[ -x "/var/ossec/bin/$TOOL" ]] || die "expected validation tool $TOOL is missing."
    "/var/ossec/bin/$TOOL" -t
done

AFTER_INSTALL_BYTES=$(df -B1 --output=avail / | tail -n 1 | tr -d ' ')
[[ "$AFTER_INSTALL_BYTES" =~ ^[0-9]+$ ]] || die 'post-install root free space could not be measured.'
(( AFTER_INSTALL_BYTES >= 20 * 1024 * 1024 * 1024 )) || die 'Manager package installation left less than 20 GiB free before first service start.'

systemctl enable wazuh-manager
systemctl start wazuh-manager
for _ in $(seq 1 30); do
    if systemctl is-active --quiet wazuh-manager; then break; fi
    sleep 2
done
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager failed to start; inspect its journal without changing the database.'
systemctl start "$SFTP_MOUNT_UNIT"
mountpoint -q "$SFTP_ALERTS_TARGET" || die 'the restricted SFTP alerts bind mount did not start.'
SFTP_MOUNT_OPTIONS=$(findmnt -n -o OPTIONS --target "$SFTP_ALERTS_TARGET")
printf '%s\n' "$SFTP_MOUNT_OPTIONS" | grep -Eq '(^|,)ro(,|$)' || die 'the SFTP alerts bind mount is not read-only.'
runuser -u "$SFTP_USER" -- test -x "$SFTP_ALERTS_TARGET" || die 'the SFTP reader cannot traverse the alerts directory.'
SFTP_WRITE_PROBE="$SFTP_ALERTS_TARGET/.cyberlab-write-probe"
if runuser -u "$SFTP_USER" -- touch "$SFTP_WRITE_PROBE" 2>/dev/null; then
    rm -f -- "$SFTP_WRITE_PROBE"
    die 'the SFTP reader unexpectedly wrote into the alerts directory; the probe file was removed.'
fi
systemctl reload ssh
systemctl is-active --quiet ssh || die 'OpenSSH is not active after loading the restricted SFTP configuration.'
systemctl enable cyberlab-wazuh-api-gateway.service
systemctl start cyberlab-wazuh-api-gateway.service
systemctl is-active --quiet cyberlab-wazuh-api-gateway.service || die 'The restricted Wazuh API gateway failed to start.'

API_INTERNAL_CODE=000
for _ in $(seq 1 30); do
    API_INTERNAL_CODE=$(curl --silent --show-error --connect-timeout 3 --max-time 8 \
        --cacert "$CA_CERT" --output /dev/null --write-out '%{http_code}' \
        'https://127.0.0.1:55001/manager/info' 2>/dev/null || true)
    [[ "$API_INTERNAL_CODE" == '401' ]] && break
    sleep 2
done
[[ "$API_INTERNAL_CODE" == '401' ]] || die 'TLS-verified loopback Wazuh API probe did not return the expected unauthenticated status.'

GATEWAY_READY=0
for _ in $(seq 1 30); do
    LISTENERS=$(ss -lntH)
    if printf '%s\n' "$LISTENERS" | grep -Fq "$MANAGER_IP:55000"; then
        GATEWAY_READY=1
        break
    fi
    sleep 1
done
(( GATEWAY_READY == 1 )) || die 'The read-only API gateway did not bind the verified host-only address before timeout.'

printf '%s\n' "$LISTENERS" | grep -Fq "$MANAGER_IP:1514" || die 'Agent receiver is not listening on the verified host-only address.'
printf '%s\n' "$LISTENERS" | grep -Fq '127.0.0.1:55001' || die 'The Wazuh API is not confined to loopback on its internal port.'
if printf '%s\n' "$LISTENERS" | grep -Eq '(^|[[:space:]])(0\.0\.0\.0|\[::\]):55001([[:space:]]|$)'; then die 'The internal Wazuh API port is exposed on a non-loopback interface.'; fi
if printf '%s\n' "$LISTENERS" | grep -Eq '(:|\])1515[[:space:]]'; then die 'Enrollment port 1515 unexpectedly listens while enrollment is disabled.'; fi

systemctl status wazuh-manager --no-pager --full | sed -n '1,10p'
printf 'Manager version: '
/var/ossec/bin/wazuh-control info -v | head -n 1
printf 'UFW: '
ufw status | head -n 1
printf 'Root available bytes after start: '
df -B1 --output=avail / | tail -n 1 | tr -d ' '
printf 'Verified loopback API unauthenticated HTTP status: %s\n' "$API_INTERNAL_CODE"
printf 'Verified SFTP mount options: %s\n' "$SFTP_MOUNT_OPTIONS"
printf 'SFTP user is chrooted, public-key-only, read-only, and restricted to the alerts directory.\n'

install -d -m 0700 /var/lib/cyberlab
printf 'manager=4.14.11-1\napi_gateway_bind=%s\napi_upstream_bind=127.0.0.1\nremote_bind=%s\n' "$MANAGER_IP" "$MANAGER_IP" > /var/lib/cyberlab/wazuh-manager-bootstrap
chmod 0600 /var/lib/cyberlab/wazuh-manager-bootstrap
printf 'MANAGER_BOOTSTRAP_PASS\n'
