from app.services.security_alert_classification import classify_wazuh_event


def test_only_explicit_ossec_lifecycle_rules_are_system_status() -> None:
    assert classify_wazuh_event("502", {"rule": {"groups": ["ossec"]}}) == "system_status"
    assert classify_wazuh_event("505", {"rule": {"groups": ["ossec", "pci_dss_10.6.1"]}}) == "system_status"
    assert classify_wazuh_event("502", {"rule": {"groups": ["custom"]}}) == "unclassified"
    assert classify_wazuh_event("999", {"rule": {"groups": ["ossec"]}}) == "unclassified"


def test_security_and_authentication_groups_are_not_manager_status() -> None:
    assert classify_wazuh_event(
        "554", {"rule": {"groups": ["ossec", "syscheck", "syscheck_entry_added"]}}
    ) == "security_event"
    assert classify_wazuh_event(
        "5715", {"rule": {"groups": ["sshd", "authentication_success", "syslog"]}}
    ) == "security_event"
    assert classify_wazuh_event("5502", {"rule": {"groups": ["pam", "syslog"]}}) == "security_event"


def test_generic_or_malformed_rule_metadata_stays_unclassified() -> None:
    assert classify_wazuh_event("1", {"rule": {"groups": ["syslog"]}}) == "unclassified"
    assert classify_wazuh_event("1", {"rule": {"groups": "syscheck"}}) == "unclassified"
    assert classify_wazuh_event("1", {}) == "unclassified"
    assert classify_wazuh_event("1", None) == "unclassified"
