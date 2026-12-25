import importlib.util
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "wazuh-manager-enrollment-configure.py"
OPERATOR = ROOT / "wazuh-manager-enable-hostonly-enrollment.sh"
SPEC = importlib.util.spec_from_file_location("wazuh_manager_enrollment_configure", HELPER)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class WazuhManagerEnrollmentConfigTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = """<ossec_config>
  <auth>
    <disabled>yes</disabled>
    <port>1515</port>
    <use_source_ip>no</use_source_ip>
    <use_password>no</use_password>
    <force>
      <enabled>yes</enabled>
      <disconnected_time enabled="yes">1h</disconnected_time>
    </force>
  </auth>
</ossec_config>
"""

    def test_enables_only_restricted_enrollment_settings(self) -> None:
        result = MODULE.enable_host_only_enrollment(self.config)
        self.assertIn("<disabled>no</disabled>", result)
        self.assertIn("<remote_enrollment>yes</remote_enrollment>", result)
        self.assertIn("<port>1515</port>", result)
        self.assertIn("<use_source_ip>yes</use_source_ip>", result)
        self.assertIn("<use_password>no</use_password>", result)
        self.assertIn("<enabled>no</enabled>", result)

    def test_missing_safe_defaults_are_added_without_rewriting_other_blocks(self) -> None:
        config = """<ossec_config>
  <global><jsonout_output>yes</jsonout_output></global>
  <auth>
    <disabled>yes</disabled>
  </auth>
</ossec_config>
"""
        result = MODULE.enable_host_only_enrollment(config)
        self.assertIn("<port>1515</port>", result)
        self.assertIn("<use_source_ip>yes</use_source_ip>", result)
        self.assertIn("<global><jsonout_output>yes</jsonout_output></global>", result)

    def test_multiple_wazuh_config_fragments_are_supported(self) -> None:
        config = """<!-- Wazuh permits repeated top-level config fragments. -->
<ossec_config>
  <global><jsonout_output>yes</jsonout_output></global>
</ossec_config>
<ossec_config>
  <auth>
    <disabled>yes</disabled>
    <port>1515</port>
  </auth>
</ossec_config>
"""
        result = MODULE.enable_host_only_enrollment(config)
        self.assertIn("<global><jsonout_output>yes</jsonout_output></global>", result)
        self.assertIn("<disabled>no</disabled>", result)
        self.assertEqual(result.count("<ossec_config>"), 2)

    def test_unexpected_content_outside_config_fragments_is_rejected(self) -> None:
        config = self.config + "<unexpected />\n"
        with self.assertRaisesRegex(ValueError, "not valid Wazuh XML"):
            MODULE.enable_host_only_enrollment(config)

    def test_configuration_update_is_idempotent(self) -> None:
        first = MODULE.enable_host_only_enrollment(self.config)
        self.assertEqual(first, MODULE.enable_host_only_enrollment(first))

    def test_invalid_xml_is_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "valid Wazuh XML"):
            MODULE.enable_host_only_enrollment("<ossec_config><auth></ossec_config>")

    def test_duplicate_auth_block_is_rejected(self) -> None:
        config = self.config.replace(
            "</ossec_config>",
            "  <auth><disabled>yes</disabled></auth>\n</ossec_config>",
        )
        with self.assertRaisesRegex(ValueError, "exactly one top-level"):
            MODULE.enable_host_only_enrollment(config)

    def test_duplicate_setting_is_rejected(self) -> None:
        config = self.config.replace("</auth>", "    <port>1516</port>\n  </auth>")
        with self.assertRaisesRegex(ValueError, "duplicate <port>"):
            MODULE.enable_host_only_enrollment(config)

    def test_duplicate_force_block_is_rejected(self) -> None:
        config = self.config.replace(
            "</auth>", "    <force><enabled>yes</enabled></force>\n  </auth>"
        )
        with self.assertRaisesRegex(ValueError, "duplicate <force>"):
            MODULE.enable_host_only_enrollment(config)

    def test_operator_limits_firewall_rules_and_has_rollback(self) -> None:
        source = OPERATOR.read_text(encoding="utf-8")
        self.assertIn(
            'ufw allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1514 proto tcp',
            source,
        )
        self.assertIn(
            'ufw allow in on "$HOST_ONLY_INTERFACE" from "$HOST_SOURCE" to "$MANAGER_IP" port 1515 proto tcp',
            source,
        )
        self.assertNotIn("ufw allow 1514/tcp", source)
        self.assertNotIn("ufw allow 1515/tcp", source)
        self.assertIn("/var/ossec/bin/wazuh-authd -t", source)
        self.assertNotIn("wazuh-control verify", source)
        self.assertIn('AUTHD_VALIDATION_LOG="$BACKUP_DIR/authd-validation.log"', source)
        validation_position = source.index("/var/ossec/bin/wazuh-authd -t")
        firewall_position = source.index('ufw allow in on "$HOST_ONLY_INTERFACE"')
        restart_position = source.index("timeout 120s systemctl restart wazuh-manager")
        self.assertLess(validation_position, firewall_position)
        self.assertLess(validation_position, restart_position)
        self.assertIn('chmod 0600 "$AUTHD_VALIDATION_LOG"', source)
        self.assertIn("systemctl restart wazuh-manager", source)
        self.assertIn('cp -a "$BACKUP_DIR/ossec.conf" "$CONFIG"', source)
        self.assertIn("ufw --force delete allow in on", source)


if __name__ == "__main__":
    unittest.main()
