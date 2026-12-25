#!/usr/bin/env bash
set -Eeuo pipefail

die() {
    printf 'WAZUH_SFTP_MOUNT_REPAIR_FAILED: %s\n' "$1" >&2
    exit 1
}

[[ "$(id -u)" -eq 0 ]] || die 'run through sudo as root.'
for required in systemd-escape systemctl systemd-analyze mountpoint install cmp; do
    command -v "$required" >/dev/null 2>&1 || die "required tool is unavailable: $required"
done

SFTP_ALERTS_TARGET=/var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts
SFTP_MOUNT_UNIT=$(systemd-escape --path --suffix=mount "$SFTP_ALERTS_TARGET")
SFTP_MOUNT_UNIT_PATH="/etc/systemd/system/$SFTP_MOUNT_UNIT"
[[ -f "$SFTP_MOUNT_UNIT_PATH" && ! -L "$SFTP_MOUNT_UNIT_PATH" ]] || die 'the expected mount unit is absent or is a symlink.'
[[ -d /var/ossec/logs/alerts ]] || die 'the Wazuh alert source directory is absent.'
systemctl is-active --quiet wazuh-manager.service || die 'Wazuh Manager is not active.'
if mountpoint -q "$SFTP_ALERTS_TARGET"; then
    die 'the SFTP alerts path is already mounted; refusing to replace a live mount unit.'
fi
UNIT_STATE=$(systemctl show "$SFTP_MOUNT_UNIT" -p ActiveState --value)
[[ "$UNIT_STATE" == inactive ]] || die "mount unit is not inactive (state=$UNIT_STATE)."

WORK_DIR=$(mktemp -d /run/cyberlab-wazuh-mount-repair.XXXXXXXX)
trap 'rm -rf -- "$WORK_DIR"' EXIT
BASELINE="$WORK_DIR/baseline.mount"
CORRECTED="$WORK_DIR/$SFTP_MOUNT_UNIT"
cat > "$BASELINE" <<'EOF'
[Unit]
Description=Read-only Wazuh alerts directory for CyberLab SFTP
Requires=wazuh-manager.service
After=wazuh-manager.service
Before=ssh.service

[Mount]
What=/var/ossec/logs/alerts
Where=/var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts
Type=none
Options=bind,ro

[Install]
WantedBy=multi-user.target
EOF
cat > "$CORRECTED" <<'EOF'
[Unit]
Description=Read-only Wazuh alerts directory for CyberLab SFTP
DefaultDependencies=no
Requires=wazuh-manager.service
After=local-fs.target wazuh-manager.service
Before=umount.target ssh.service
Conflicts=umount.target

[Mount]
What=/var/ossec/logs/alerts
Where=/var/lib/cyberlab-wazuh-sftp/var/ossec/logs/alerts
Type=none
Options=bind,ro

[Install]
WantedBy=multi-user.target
EOF

if cmp -s "$SFTP_MOUNT_UNIT_PATH" "$CORRECTED"; then
    systemd-analyze verify "$SFTP_MOUNT_UNIT_PATH" || die 'the existing corrected mount unit failed systemd verification.'
    if systemctl is-enabled --quiet "$SFTP_MOUNT_UNIT"; then
        systemctl disable "$SFTP_MOUNT_UNIT" || die 'could not suppress automatic mount activation before cursor review.'
    fi
    systemctl daemon-reload || die 'systemd daemon-reload failed.'
    printf 'WAZUH_SFTP_MOUNT_ORDERING_READY unit=%s active=inactive auto_start=disabled changed=no\n' "$SFTP_MOUNT_UNIT"
    exit 0
fi

cmp -s "$SFTP_MOUNT_UNIT_PATH" "$BASELINE" || die 'the mount unit differs from both the known baseline and reviewed correction.'
BASELINE_ENABLE_STATE=$(systemctl is-enabled "$SFTP_MOUNT_UNIT" 2>/dev/null || true)
[[ "$BASELINE_ENABLE_STATE" == enabled ]] || die "the baseline mount enable state is unexpected ($BASELINE_ENABLE_STATE)."
BACKUP_ROOT=/var/backups/cyberlab-wazuh
install -d -o root -g root -m 0700 "$BACKUP_ROOT"
BACKUP_DIR=$(mktemp -d "$BACKUP_ROOT/sftp-mount-ordering-XXXXXXXX")
chmod 0700 "$BACKUP_DIR"
BACKUP_FILE="$BACKUP_DIR/$SFTP_MOUNT_UNIT"
cp -p -- "$SFTP_MOUNT_UNIT_PATH" "$BACKUP_FILE"

systemd-analyze verify "$CORRECTED" >/dev/null 2>&1 || die 'the reviewed corrected mount unit failed systemd verification; no changes made.'
install -o root -g root -m 0644 -- "$CORRECTED" "$SFTP_MOUNT_UNIT_PATH"
if ! systemd-analyze verify "$SFTP_MOUNT_UNIT_PATH" >/dev/null 2>&1; then
    cp -p -- "$BACKUP_FILE" "$SFTP_MOUNT_UNIT_PATH"
    systemctl daemon-reload >/dev/null 2>&1 || true
    die "systemd verification failed; the original unit was restored from $BACKUP_DIR."
fi
if systemctl is-enabled --quiet "$SFTP_MOUNT_UNIT" && ! systemctl disable "$SFTP_MOUNT_UNIT"; then
    cp -p -- "$BACKUP_FILE" "$SFTP_MOUNT_UNIT_PATH"
    systemctl enable "$SFTP_MOUNT_UNIT" >/dev/null 2>&1 || true
    systemctl daemon-reload >/dev/null 2>&1 || true
    die "could not disable automatic mount activation; the original unit was restored from $BACKUP_DIR."
fi
if ! systemctl daemon-reload; then
    cp -p -- "$BACKUP_FILE" "$SFTP_MOUNT_UNIT_PATH"
    systemctl enable "$SFTP_MOUNT_UNIT" >/dev/null 2>&1 || true
    systemctl daemon-reload >/dev/null 2>&1 || true
    die "systemd daemon-reload failed; the original unit was restored from $BACKUP_DIR."
fi

if mountpoint -q "$SFTP_ALERTS_TARGET" || systemctl is-active --quiet "$SFTP_MOUNT_UNIT"; then
    die 'the mount became active unexpectedly after reload; do not restart the Collector and inspect state.'
fi
printf 'WAZUH_SFTP_MOUNT_ORDERING_READY unit=%s active=inactive auto_start=disabled changed=yes backup=%s\n' \
    "$SFTP_MOUNT_UNIT" "$BACKUP_DIR"
printf 'No mount was started. Review the production checkpoint and historical-ingest scope before enabling or starting this unit.\n'
