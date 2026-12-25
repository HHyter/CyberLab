import importlib.util
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "wazuh-manager-configure.py"
BOOTSTRAP = Path(__file__).resolve().parents[1] / "wazuh-manager-first-boot.sh"
PROVISION = Path(__file__).resolve().parents[1] / "provision-wazuh-manager.ps1"
CA_REPAIR = Path(__file__).resolve().parents[1] / "repair-wazuh-manager-ca.sh"
MOUNT_REPAIR = Path(__file__).resolve().parents[1] / "repair-wazuh-sftp-mount-ordering.sh"
MOUNT_REPAIR_WRAPPER = Path(__file__).resolve().parents[1] / "prepare-wazuh-sftp-mount-ordering.ps1"
SPEC = importlib.util.spec_from_file_location("wazuh_manager_configure", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class WazuhManagerConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.ossec = """<ossec_config>
  <global>
    <jsonout_output>yes</jsonout_output>
  </global>
  <remote>
    <connection>secure</connection>
    <port>1514</port>
    <protocol>tcp</protocol>
    <queue_size>131072</queue_size>
  </remote>
  <vulnerability-detection>
    <enabled>yes</enabled>
  </vulnerability-detection>
  <indexer>
    <enabled>yes</enabled>
    <hosts><host>https://0.0.0.0:9200</host></hosts>
  </indexer>
  <global>
    <white_list>127.0.0.1</white_list>
  </global>
  <auth>
    <disabled>no</disabled>
    <port>1515</port>
  </auth>
</ossec_config>
"""
        self.api = """# USE THIS FILE AS A TEMPLATE
# host: ['0.0.0.0', '::']
# port: 55000
# https:
#  enabled: yes
#  key: \"server.key\"
#  cert: \"server.crt\"
"""

    def test_prepares_manager_only_listener_and_reduces_default_exposure(self) -> None:
        result = MODULE.prepare_ossec_config(self.ossec, "192.0.2.10")
        self.assertIn("<local_ip>192.0.2.10</local_ip>", result)
        self.assertIn("<indexer>\n    <enabled>no</enabled>", result)
        self.assertIn("<vulnerability-detection>\n    <enabled>no</enabled>", result)
        self.assertIn("<auth>\n    <disabled>yes</disabled>", result)
        self.assertEqual(result.count("<global>"), 2)
        self.assertEqual(result.count("<jsonout_output>yes</jsonout_output>"), 1)

    def test_configuration_preparation_is_idempotent(self) -> None:
        first = MODULE.prepare_ossec_config(self.ossec, "192.0.2.10")
        second = MODULE.prepare_ossec_config(first, "192.0.2.10")
        self.assertEqual(first, second)
        api_first = MODULE.prepare_api_config(self.api)
        self.assertIn("host: ['127.0.0.1']", api_first)
        self.assertIn("port: 55001", api_first)
        self.assertEqual(MODULE.prepare_api_config(api_first), api_first)

    def test_unknown_remote_topology_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "secure TCP/1514"):
            MODULE.prepare_ossec_config(self.ossec.replace("<port>1514</port>", "<port>1516</port>"), "192.0.2.10")

    def test_unrecognized_active_api_configuration_is_preserved(self) -> None:
        with self.assertRaisesRegex(ValueError, "already has active settings"):
            MODULE.prepare_api_config(self.api + "host: ['0.0.0.0']\n")

    def test_initial_manager_firewall_does_not_open_agent_transport(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        self.assertIn("for PORT in 22 55000; do", bootstrap)
        self.assertNotIn("for PORT in 22 1514 55000; do", bootstrap)

    def test_api_is_loopback_only_behind_host_only_gateway(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        api = MODULE.prepare_api_config(self.api)
        self.assertIn("host: ['127.0.0.1']", api)
        self.assertIn("port: 55001", api)
        self.assertIn("subjectAltName=IP:$MANAGER_IP,IP:127.0.0.1", bootstrap)
        self.assertIn("--bind-ip $MANAGER_IP --allowed-peer $HOST_SOURCE", bootstrap)
        self.assertIn('"$MANAGER_IP:55000"', bootstrap)
        self.assertIn("https://127.0.0.1:55001/manager/info", bootstrap)
        self.assertIn(":(1514|1515|55000|55001)$", bootstrap)

    def test_guest_stage_cleanup_is_scoped_after_path_validation(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        self.assertIn('[[ "$#" -eq 9 ]]', bootstrap)
        self.assertIn("SFTP_PUBLIC_KEY_FILE=$9", bootstrap)
        package_guard = bootstrap.index("[[ \"$PACKAGE\" =~ ^/tmp/cyberlab-wazuh-manager-")
        stage_guard = bootstrap.index("STAGING_DIR=$(dirname \"$PACKAGE\")")
        cleanup_trap = bootstrap.index("trap cleanup_staging EXIT")
        self.assertLess(package_guard, stage_guard)
        self.assertLess(stage_guard, cleanup_trap)
        self.assertIn('&& ! -L "$STAGING_DIR"', bootstrap)

    def test_package_policy_cleanup_does_not_replace_stage_cleanup(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        install_trap = bootstrap.index("trap cleanup_package_install EXIT")
        apt_install = bootstrap.index('DEBIAN_FRONTEND=noninteractive apt-get install -y "$PACKAGE"')
        stage_trap_restore = bootstrap.index("trap cleanup_staging EXIT", apt_install)
        self.assertLess(install_trap, apt_install)
        self.assertLess(apt_install, stage_trap_restore)
        self.assertIn("cleanup_policy\n    cleanup_staging", bootstrap)

    def test_gateway_certificate_group_matches_verified_manager_package(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        self.assertIn("getent group wazuh", bootstrap)
        self.assertIn('chown root:wazuh "$SERVER_KEY" "$SERVER_CERT"', bootstrap)
        self.assertIn("SupplementaryGroups=wazuh", bootstrap)
        self.assertNotIn("getent group ossec", bootstrap)

    def test_gateway_artifact_preflight_runs_before_firewall_changes(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        guard = bootstrap.index("pre-existing CyberLab gateway artifacts were found")
        firewall = bootstrap.index("ufw --force default deny incoming")
        self.assertLess(guard, firewall)

    def test_sftp_reader_is_chrooted_public_key_only_and_readonly(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        for required in (
            "ChrootDirectory $SFTP_CHROOT",
            "ForceCommand internal-sftp -R -d /var/ossec/logs/alerts",
            "AuthenticationMethods publickey",
            "PasswordAuthentication no",
            'Options=bind,ro',
            'from=\"%s\",restrict,command=\"internal-sftp -R -d /var/ossec/logs/alerts\"',
            'runuser -u \"$SFTP_USER\" -- touch \"$SFTP_WRITE_PROBE\"',
            'chown root:root \"$SFTP_AUTH_FILE\"',
            'chmod 0644 \"$SFTP_AUTH_FILE\"',
        ):
            with self.subTest(required=required):
                self.assertIn(required, bootstrap)
        self.assertNotIn('chmod 0600 \"$SFTP_AUTH_FILE\"', bootstrap)

    def test_sftp_mount_avoids_local_fs_ordering_cycle(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        unit_start = bootstrap.index('cat > "$SFTP_MOUNT_UNIT_PATH" <<EOF')
        unit_end = bootstrap.index("\nEOF", unit_start)
        mount_unit = bootstrap[unit_start:unit_end]
        for required in (
            "DefaultDependencies=no",
            "Requires=wazuh-manager.service",
            "After=local-fs.target wazuh-manager.service",
            "Before=umount.target ssh.service",
            "Conflicts=umount.target",
            "Options=bind,ro",
        ):
            with self.subTest(required=required):
                self.assertIn(required, mount_unit)
        self.assertNotIn("Before=local-fs.target", mount_unit)

    def test_live_sftp_mount_repair_is_backed_up_and_never_starts_mount(self) -> None:
        repair = MOUNT_REPAIR.read_text(encoding="utf-8")
        for required in (
            'mountpoint -q "$SFTP_ALERTS_TARGET"',
            "systemctl is-active --quiet wazuh-manager.service",
            "systemd-analyze verify",
            'cp -p -- "$SFTP_MOUNT_UNIT_PATH" "$BACKUP_FILE"',
            "DefaultDependencies=no",
            "After=local-fs.target wazuh-manager.service",
            "systemctl disable",
            "systemctl daemon-reload",
            "Options=bind,ro",
            "No mount was started.",
        ):
            with self.subTest(required=required):
                self.assertIn(required, repair)
        self.assertNotIn("systemctl start", repair)
        self.assertNotIn("mount -o", repair)

    def test_live_sftp_mount_repair_wrapper_pins_ssh_and_uses_interactive_sudo(self) -> None:
        wrapper = MOUNT_REPAIR_WRAPPER.read_text(encoding="utf-8")
        for required in (
            "HostKeyAlias=cyberlab-wazuh",
            "StrictHostKeyChecking=yes",
            "IdentitiesOnly=yes",
            "sudo /bin/bash --",
            "& $ssh -tt",
        ):
            with self.subTest(required=required):
                self.assertIn(required, wrapper)
        self.assertNotIn("password", wrapper.casefold())

    def test_sftp_configuration_is_validated_before_ssh_reload(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        validate = bootstrap.index("if ! /usr/sbin/sshd -t")
        reload_ssh = bootstrap.index("systemctl reload ssh")
        self.assertLess(validate, reload_ssh)
        self.assertIn("sshd -T -C", bootstrap)
        self.assertIn("AuthorizedKeysFile /etc/ssh/authorized_keys/%u", bootstrap)

    def test_gateway_listener_startup_is_polled_before_failure(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        gateway_service_start = bootstrap.index("systemctl start cyberlab-wazuh-api-gateway.service")
        listener_poll = bootstrap.index("GATEWAY_READY=0", gateway_service_start)
        timeout_failure = bootstrap.index("The read-only API gateway did not bind", listener_poll)
        manager_bootstrap_record = bootstrap.index("wazuh-manager-bootstrap", timeout_failure)
        self.assertLess(gateway_service_start, listener_poll)
        self.assertLess(listener_poll, timeout_failure)
        self.assertLess(timeout_failure, manager_bootstrap_record)
        self.assertIn("for _ in $(seq 1 30)", bootstrap[listener_poll:timeout_failure])

    def test_generated_api_ca_has_tls_client_trust_extensions(self) -> None:
        bootstrap = BOOTSTRAP.read_text(encoding="utf-8")
        self.assertIn("-addext 'basicConstraints=critical,CA:TRUE'", bootstrap)
        self.assertIn("-addext 'keyUsage=critical,keyCertSign,cRLSign'", bootstrap)
        self.assertIn("subjectKeyIdentifier=hash", bootstrap)
        self.assertIn("authorityKeyIdentifier=keyid,issuer", bootstrap)

    def test_live_ca_repair_is_key_preserving_and_rolls_back(self) -> None:
        repair = CA_REPAIR.read_text(encoding="utf-8")
        self.assertIn('openssl req -x509 -new -key "$CA_KEY"', repair)
        self.assertIn('openssl req -new -key "$SERVER_KEY"', repair)
        self.assertIn('cp -p "$CA_CERT" "$BACKUP_DIR/ca.crt"', repair)
        self.assertIn('RESTORING_PREVIOUS_CERTIFICATES', repair)
        self.assertIn('systemctl restart cyberlab-wazuh-api-gateway.service', repair)
        self.assertIn('openssl verify -CAfile "$WORK/ca.crt" "$WORK/server.crt"', repair)

    def test_private_keys_are_outside_repository_acl_restricted_and_host_key_pinned(self) -> None:
        provision = PROVISION.read_text(encoding="utf-8")
        self.assertIn("Join-Path $sshDirectory 'cyberlab-wazuh-alert-reader-ed25519'", provision)
        self.assertIn("Join-Path $sshDirectory 'known_hosts.cyberlab-wazuh-alert-reader'", provision)
        self.assertIn("Protect-PrivateKeyAcl $adminKey", provision)
        self.assertIn("Protect-PrivateKeyAcl $collectorKey", provision)
        self.assertIn("function Invoke-SshKeygen([string]$Executable, [string]$Arguments)", provision)
        self.assertIn("('-y -f \"' + $Path + '\"')", provision)
        self.assertIn("-N \"\" -C \"CyberLab Wazuh alerts reader\"", provision)
        self.assertIn("WaitForExit(10000)", provision)
        self.assertNotIn("sshKeygen -y -P ''", provision)
        self.assertNotIn("sshKeygen -q -t ed25519 -N ''", provision)
        self.assertIn("'/inheritance:r' '/grant:r'", provision)
        self.assertIn("'/remove:g' $identity", provision)
        self.assertIn("$remainingAllow.Count", provision)
        self.assertNotIn("Set-Acl -LiteralPath $Path", provision)
        self.assertIn("$derivedAdminPublicKey -ne $storedAdminPublicKey", provision)
        self.assertIn("$derivedCollectorPublicKey -ne $collectorPublicKey", provision)
        self.assertNotIn("collectorPublicKey -replace ' CyberLab Wazuh alerts reader$'", provision)
        self.assertIn("StrictHostKeyChecking=yes", provision)
        self.assertRegex(provision, r"\$bootstrapOptions = @\([\s\S]*?'-o', \('UserKnownHostsFile=' \+ \$knownHosts\)")
        self.assertRegex(provision, r"\$keyOptions = @\([\s\S]*?'-o', \('UserKnownHostsFile=' \+ \$knownHosts\)")
        self.assertRegex(provision, r"\$bootstrapOptions = @\([\s\S]*?'-i', \$adminKey[\s\S]*?'PreferredAuthentications=publickey,password'")
        self.assertNotIn("'PubkeyAuthentication=no'", provision)
        self.assertIn("-lf $collectorKnownHosts", provision)


if __name__ == "__main__":
    unittest.main()
