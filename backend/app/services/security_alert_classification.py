"""Conservative classification of Wazuh alert records for operator workflows."""

from __future__ import annotations

from typing import Literal

AlertEventCategory = Literal["security_event", "system_status", "unclassified"]

# Wazuh's default OSSEC rules 501–505 describe agent/manager lifecycle status.
# Requiring the parent `ossec` group prevents a custom rule with a reused ID
# from being silently presented as service telemetry.
SYSTEM_STATUS_RULE_IDS = frozenset({"501", "502", "503", "504", "505"})

# Only groups that identify security, authentication, integrity, or audit
# activity are treated as security events. Generic groups such as `syslog`
# alone are deliberately insufficient.
SECURITY_EVENT_GROUPS = frozenset(
    {
        "access_control",
        "attacks",
        "audit",
        "authentication_failed",
        "authentication_success",
        "dpkg",
        "firewall",
        "malware",
        "pam",
        "rootcheck",
        "sshd",
        "sudo",
        "syscheck",
        "vulnerability-detector",
        "web",
    }
)


def classify_wazuh_event(rule_id: str, raw_json: object) -> AlertEventCategory:
    """Classify only on explicit Wazuh rule metadata; never infer from severity/text."""
    if not isinstance(raw_json, dict):
        return "unclassified"
    rule = raw_json.get("rule")
    if not isinstance(rule, dict):
        return "unclassified"
    raw_groups = rule.get("groups")
    if not isinstance(raw_groups, list) or not all(isinstance(group, str) for group in raw_groups):
        return "unclassified"
    groups = set(raw_groups)
    if rule_id in SYSTEM_STATUS_RULE_IDS and "ossec" in groups:
        return "system_status"
    if groups.intersection(SECURITY_EVENT_GROUPS):
        return "security_event"
    return "unclassified"
