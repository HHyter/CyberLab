#!/usr/bin/env python3
"""Prepare a minimal Wazuh 4.14 Manager-only configuration without starting services."""

from __future__ import annotations

import argparse
import ipaddress
import re
from pathlib import Path


def _replace_one_block(text: str, name: str, replacement: str) -> str:
    pattern = re.compile(rf"<{re.escape(name)}\s*>.*?</{re.escape(name)}\s*>", re.DOTALL)
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one <{name}> block, found {len(matches)}")
    return pattern.sub(replacement, text, count=1)


def prepare_ossec_config(text: str, manager_ip: str) -> str:
    remotes = list(re.finditer(r"<remote\s*>.*?</remote\s*>", text, re.DOTALL))
    selected = [
        item
        for item in remotes
        if re.search(r"<connection>\s*secure\s*</connection>", item.group(0))
        and re.search(r"<port>\s*1514\s*</port>", item.group(0))
    ]
    if len(selected) != 1:
        raise ValueError(f"expected one secure TCP/1514 remote block, found {len(selected)}")

    remote = selected[0].group(0)
    local_ip = re.compile(r"<local_ip>.*?</local_ip>", re.DOTALL)
    local_ip_matches = list(local_ip.finditer(remote))
    if local_ip_matches:
        if len(local_ip_matches) != 1:
            raise ValueError("remote block contains multiple local_ip values")
        remote = local_ip.sub(f"<local_ip>{manager_ip}</local_ip>", remote, count=1)
    else:
        remote, count = re.subn(
            r"(<port>\s*1514\s*</port>)",
            rf"\1\n    <local_ip>{manager_ip}</local_ip>",
            remote,
            count=1,
        )
        if count != 1:
            raise ValueError("could not add local_ip to the secure Agent listener")

    remote, count = re.subn(
        r"<protocol>.*?</protocol>", "<protocol>tcp</protocol>", remote, count=1, flags=re.DOTALL
    )
    if count != 1:
        raise ValueError("could not enforce TCP-only Agent communication")
    text = text[: selected[0].start()] + remote + text[selected[0].end() :]

    text = _replace_one_block(text, "indexer", "<indexer>\n    <enabled>no</enabled>\n  </indexer>")
    text = _replace_one_block(
        text,
        "vulnerability-detection",
        "<vulnerability-detection>\n    <enabled>no</enabled>\n  </vulnerability-detection>",
    )

    auth_matches = list(re.finditer(r"<auth\s*>.*?</auth\s*>", text, re.DOTALL))
    if len(auth_matches) != 1:
        raise ValueError(f"expected one <auth> block, found {len(auth_matches)}")
    auth = auth_matches[0].group(0)
    auth, count = re.subn(r"<disabled>.*?</disabled>", "<disabled>yes</disabled>", auth, count=1, flags=re.DOTALL)
    if count != 1:
        raise ValueError("could not disable the enrollment listener")
    text = text[: auth_matches[0].start()] + auth + text[auth_matches[0].end() :]

    global_blocks = [
        item
        for item in re.finditer(r"<global\s*>.*?</global\s*>", text, re.DOTALL)
        if "<jsonout_output>" in item.group(0)
    ]
    if len(global_blocks) != 1:
        raise ValueError(f"expected one primary global block with jsonout_output, found {len(global_blocks)}")
    global_block = global_blocks[0].group(0)
    global_block, count = re.subn(
        r"<jsonout_output>.*?</jsonout_output>",
        "<jsonout_output>yes</jsonout_output>",
        global_block,
        count=1,
        flags=re.DOTALL,
    )
    if count == 0:
        global_block = global_block.replace("</global>", "    <jsonout_output>yes</jsonout_output>\n  </global>")
    elif count != 1:
        raise ValueError("primary global block contains multiple jsonout_output values")
    text = text[: global_blocks[0].start()] + global_block + text[global_blocks[0].end() :]

    return text


def prepare_api_config(template: str) -> str:
    active = [line.strip() for line in template.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    expected = [
        "host: ['127.0.0.1']",
        "port: 55001",
        "drop_privileges: yes",
        "https:",
        "enabled: yes",
        'key: "server.key"',
        'cert: "server.crt"',
        "use_ca: no",
        'ssl_protocol: "TLSv1.2"',
        "logs:",
        'level: "info"',
        'format: "plain"',
    ]
    if active:
        normalized = [re.sub(r"^\s+", "", line) for line in active]
        if normalized != expected:
            raise ValueError("API YAML already has active settings; refusing to overwrite them")
        return _api_config()
    if "# host:" not in template or "# https:" not in template:
        raise ValueError("API YAML does not match the signed 4.14 package template")
    return _api_config()


def _api_config() -> str:
    return (
        "host: ['127.0.0.1']\n"
        "port: 55001\n"
        "drop_privileges: yes\n"
        "https:\n"
        "  enabled: yes\n"
        '  key: "server.key"\n'
        '  cert: "server.crt"\n'
        "  use_ca: no\n"
        '  ssl_protocol: "TLSv1.2"\n'
        "logs:\n"
        '  level: "info"\n'
        '  format: "plain"\n'
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manager-ip", required=True)
    parser.add_argument("ossec_config", type=Path)
    parser.add_argument("api_config", type=Path)
    args = parser.parse_args()
    manager_ip = str(ipaddress.ip_address(args.manager_ip))
    if ":" in manager_ip:
        raise SystemExit("manager-ip must be IPv4")

    ossec_text = args.ossec_config.read_text(encoding="utf-8")
    api_text = args.api_config.read_text(encoding="utf-8")
    prepared_ossec = prepare_ossec_config(ossec_text, manager_ip)
    prepared_api = prepare_api_config(api_text)
    args.ossec_config.write_text(prepared_ossec, encoding="utf-8")
    args.api_config.write_text(prepared_api, encoding="utf-8")
    print(f"WAZUH_CONFIG_PREPARED api_and_agent_bind={manager_ip} indexer=disabled enrollment=disabled")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
