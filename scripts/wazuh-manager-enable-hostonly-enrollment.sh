#!/usr/bin/env bash
set -Eeuo pipefail

die() {
    printf 'WAZUH ENROLLMENT SETUP FAILED: %s\n' "$1" >&2
    exit 1
}

[[ "$EUID" -eq 0 ]] || die 'run this script with sudo from the Ubuntu guest.'
[[ "$#" -eq 3 ]] || die 'usage: script MANAGER_VMNET1_IPV4 WINDOWS_VMNET1_SOURCE_IPV4 VMNET1_INTERFACE'
MANAGER_IP=$1
HOST_SOURCE=$2
HOST_ONLY_INTERFACE=$3
[[ "$MANAGER_IP" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || die 'manager address must be IPv4.'
[[ "$HOST_SOURCE" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || die 'Windows source address must be IPv4.'
[[ "$HOST_ONLY_INTERFACE" =~ ^[A-Za-z0-9_.:-]{1,32}$ ]] || die 'invalid host-only interface name.'
python3 - "$MANAGER_IP" "$HOST_SOURCE" <<'PY' || die 'invalid IPv4 address.'
import ipaddress
import sys
for value in sys.argv[1:]:
    ipaddress.IPv4Address(value)
PY

CONFIG=/var/ossec/etc/ossec.conf
SCRIPT_DIR=$(dirname -- "$0")
HELPER="$SCRIPT_DIR/wazuh-manager-enrollment-configure.py"
[[ -x /var/ossec/bin/wazuh-control && -x /var/ossec/bin/wazuh-authd && -f "$CONFIG" && -f "$HELPER" ]] || die 'expected Wazuh 4.x Manager configuration files are missing.'
VERSION=$(dpkg-query -W --showformat=\${Version} wazuh-manager 2>/dev/null || true)
[[ "$VERSION" == 4.14.11-1* ]] || die 'installed Manager is not the reviewed Wazuh 4.14.11-1 build.'
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager is not active; preserve the current service state.'
command -v ufw >/dev/null 2>&1 || die 'UFW is unavailable.'
[[ "$(ufw status | head -n 1)" == 'Status: active' ]] || die 'UFW is not active; preserve and review the existing policy.'
ufw status verbose | grep -Eq '^Default: deny \(incoming\), allow \(outgoing\)' || die 'UFW default policy differs from the reviewed baseline.'
ip -o -4 addr show dev "$HOST_ONLY_INTERFACE" | grep -Fq "inet $MANAGER_IP/" || die 'the supplied manager address is not assigned to the selected guest interface.'
ss -lntH | awk '{print $4}' | grep -Fxq "$MANAGER_IP:1514" || die 'the existing secure Agent listener is not bound to the expected host-only address.'

ADDED_RULES=$(ufw show added)
ADDED_1514=0
ADDED_1515=0
NEED_1514=0
NEED_1515=0
for PORT in 1514 1515; do
    BASE_RULE="ufw allow in on $HOST_ONLY_INTERFACE from $HOST_SOURCE to $MANAGER_IP port $PORT proto tcp"
    PORT_RULES=$(printf '%s\n' "$ADDED_RULES" | grep -E "port $PORT proto tcp([[:space:]]|$)" || true)
    if [[ -n "$PORT_RULES" ]]; then
        while IFS= read -r RULE_LINE; do
            [[ "$RULE_LINE" == *"$BASE_RULE"* ]] || die "an unexpected UFW rule already references TCP/$PORT; no rule was changed."
        done <<< "$PORT_RULES"
    fi
    STATUS_RULES=$(ufw status verbose | grep -E "$PORT/tcp" || true)
    if [[ -n "$STATUS_RULES" ]]; then
        while IFS= read -r RULE_LINE; do
            [[ "$RULE_LINE" == *"$HOST_ONLY_INTERFACE"* && "$RULE_LINE" == *"$HOST_SOURCE"* ]] ||
                die "an unexpected active UFW entry already references TCP/$PORT; no rule was changed."
        done <<< "$STATUS_RULES"
    fi
    if ! printf '%s\n' "$PORT_RULES" | grep -Fq "$BASE_RULE"; then
        if [[ "$PORT" == 1514 ]]; then NEED_1514=1; else NEED_1515=1; fi
    fi
done

BACKUP_DIR="/var/backups/cyberlab-wazuh/agent-enrollment-$(date -u +%Y%m%dT%H%M%SZ)-$$"
install -d -o root -g root -m 0700 "$BACKUP_DIR"
cp -a "$CONFIG" "$BACKUP_DIR/ossec.conf"
ufw status numbered > "$BACKUP_DIR/ufw-status-numbered.txt"
printf 'version=%s\ninterface=%s\nmanager=%s\nsource=%s\n' "$VERSION" "$HOST_ONLY_INTERFACE" "$MANAGER_IP" "$HOST_SOURCE" > "$BACKUP_DIR/metadata.txt"
chmod 0600 "$BACKUP_DIR/metadata.txt" "$BACKUP_DIR/ufw-status-numbered.txt"

CONFIG_CHANGED=0
FIREWALL_CHANGED=0
RESTART_ATTEMPTED=0
ROLLBACK_ENABLED=1
rollback() {
    RESULT=$?
    if [[ "$RESULT" -ne 0 && "$ROLLBACK_ENABLED" -eq 1 ]]; then
        printf 'Attempting scoped rollback from %s\n' "$BACKUP_DIR" >&2
        if [[ "$CONFIG_CHANGED" -eq 1 ]]; then
            cp -a "$BACKUP_DIR/ossec.conf" "$CONFIG"
        fi
        if [[ "$ADDED_1515" -eq 1 ]]; then
            ufw --force delete allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1515 proto tcp >/dev/null 2>&1 || true
        fi
        if [[ "$ADDED_1514" -eq 1 ]]; then
            ufw --force delete allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1514 proto tcp >/dev/null 2>&1 || true
        fi
        if [[ "$RESTART_ATTEMPTED" -eq 1 ]]; then
            systemctl restart wazuh-manager >/dev/null 2>&1 || true
        fi
        printf 'Scoped rollback attempted; inspect Manager service and UFW status before retrying.\n' >&2
    fi
    return "$RESULT"
}
trap rollback EXIT

BEFORE_HASH=$(sha256sum "$CONFIG" | awk '{print $1}')
CONFIG_CHANGED=1
python3 "$HELPER" --apply "$CONFIG" >/dev/null
AFTER_HASH=$(sha256sum "$CONFIG" | awk '{print $1}')
if [[ "$BEFORE_HASH" == "$AFTER_HASH" ]]; then CONFIG_CHANGED=0; fi
AUTHD_VALIDATION_LOG="$BACKUP_DIR/authd-validation.log"
if ! /var/ossec/bin/wazuh-authd -t >"$AUTHD_VALIDATION_LOG" 2>&1; then
    chmod 0600 "$AUTHD_VALIDATION_LOG"
    printf 'Wazuh enrollment configuration validation failed; root-only diagnostic: %s\n' "$AUTHD_VALIDATION_LOG" >&2
    grep -Ei 'error|critical|invalid|failed|xml' "$AUTHD_VALIDATION_LOG" | tail -n 20 >&2 || true
    die 'Wazuh auth configuration validation failed.'
fi
chmod 0600 "$AUTHD_VALIDATION_LOG"

if [[ "$NEED_1514" -eq 1 ]]; then
    ufw allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1514 proto tcp comment 'CyberLab Wazuh Agent' >/dev/null
    ADDED_1514=1
    FIREWALL_CHANGED=1
fi
if [[ "$NEED_1515" -eq 1 ]]; then
    ufw allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1515 proto tcp comment 'CyberLab Wazuh Agent' >/dev/null
    ADDED_1515=1
    FIREWALL_CHANGED=1
fi

if [[ "$CONFIG_CHANGED" -eq 1 ]]; then
    RESTART_ATTEMPTED=1
    timeout 120s systemctl restart wazuh-manager || die 'Wazuh Manager restart failed.'
fi
for _ in $(seq 1 30); do
    systemctl is-active --quiet wazuh-manager && break
    sleep 1
done
systemctl is-active --quiet wazuh-manager || die 'Wazuh Manager did not return to active state.'
ss -lntH | awk '{print $4}' | grep -Eq '(^|:)1515$' || die 'Wazuh enrollment listener 1515 did not start.'
ss -lntH | awk '{print $4}' | grep -Fxq "$MANAGER_IP:1514" || die 'Wazuh Agent listener 1514 is no longer bound to the host-only address.'

CURRENT_RULES=$(ufw show added)
for PORT in 1514 1515; do
    EXPECTED="ufw allow in on $HOST_ONLY_INTERFACE from $HOST_SOURCE to $MANAGER_IP port $PORT proto tcp"
    printf '%s\n' "$CURRENT_RULES" | grep -Fq "$EXPECTED" || die "the exact host-only TCP/$PORT rule did not validate."
done

ROLLBACK_ENABLED=0
printf 'WAZUH_HOST_ONLY_ENROLLMENT_READY manager_version=%s ports=1514,1515 source_restricted=true service=active backup=%s\n' "$VERSION" "$BACKUP_DIR"
