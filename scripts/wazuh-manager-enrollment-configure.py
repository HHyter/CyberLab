#!/usr/bin/env python3
"""Enable only the approved Wazuh 4.x host-only enrollment settings."""

from __future__ import annotations

import argparse
import os
import re
import stat
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def _auth_block(text: str) -> re.Match[str]:
    pattern = re.compile(
        r"(?m)^(?P<indent>[ \t]*)<auth\s*>[ \t]*\r?\n"
        r"(?P<body>.*?)^(?P=indent)</auth\s*>[ \t]*$",
        re.DOTALL,
    )
    matches = list(pattern.finditer(text))
    if len(matches) != 1:
        raise ValueError(f"expected exactly one formatted <auth> block, found {len(matches)}")
    return matches[0]


def _set_scalar(body: str, indent: str, tag: str, value: str) -> str:
    pattern = re.compile(
        rf"(?m)^{re.escape(indent)}<{re.escape(tag)}\s*>[^<]*</{re.escape(tag)}\s*>[ \t]*$"
    )
    matches = list(pattern.finditer(body))
    if len(matches) > 1:
        raise ValueError(f"authentication block has duplicate <{tag}> values")
    replacement = f"{indent}<{tag}>{value}</{tag}>"
    if matches:
        item = matches[0]
        return body[: item.start()] + replacement + body[item.end() :]
    return f"{body.rstrip()}\n{replacement}\n"


def _disable_replacement(body: str, child_indent: str) -> str:
    pattern = re.compile(
        rf"(?m)^{re.escape(child_indent)}<force\s*>[ \t]*\r?\n"
        rf"(?P<force_body>.*?)^{re.escape(child_indent)}</force\s*>[ \t]*$",
        re.DOTALL,
    )
    blocks = list(pattern.finditer(body))
    if len(blocks) > 1:
        raise ValueError("authentication block has duplicate <force> blocks")
    if not blocks:
        block = (
            f"{child_indent}<force>\n"
            f"{child_indent}  <enabled>no</enabled>\n"
            f"{child_indent}</force>"
        )
        return f"{body.rstrip()}\n{block}\n"
    force_indent = child_indent + "  "
    force_body = _set_scalar(blocks[0].group("force_body"), force_indent, "enabled", "no")
    replacement = f"{child_indent}<force>\n{force_body.rstrip()}\n{child_indent}</force>"
    item = blocks[0]
    return body[: item.start()] + replacement + body[item.end() :]


def _parse_config_roots(text: str) -> list[ET.Element]:
    root_pattern = re.compile(
        r"(?m)^[ \t]*<ossec_config\s*>[ \t]*\r?\n"
        r".*?^[ \t]*</ossec_config\s*>[ \t]*$",
        re.DOTALL,
    )
    fragments = list(root_pattern.finditer(text))
    if not fragments:
        raise ValueError("manager configuration has no <ossec_config> blocks")
    remainder = root_pattern.sub("", text)
    remainder = re.sub(r"(?s)<!--.*?-->", "", remainder)
    remainder = re.sub(r"(?m)^[ \t]*<\?xml[^?]*\?>[ \t]*$", "", remainder)
    if remainder.strip():
        raise ValueError("manager configuration has unexpected content outside its config blocks")
    roots: list[ET.Element] = []
    for fragment in fragments:
        try:
            roots.append(ET.fromstring(fragment.group(0)))
        except ET.ParseError as exc:
            raise ValueError("manager configuration contains a malformed <ossec_config> block") from exc
    return roots


def enable_host_only_enrollment(text: str) -> str:
    try:
        roots = _parse_config_roots(text)
    except ValueError as exc:
        raise ValueError("manager configuration is not valid Wazuh XML") from exc
    auth_nodes = [node for root in roots for node in root.findall("auth")]
    if len(auth_nodes) != 1:
        raise ValueError("expected exactly one top-level <auth> block")
    auth_node = auth_nodes[0]
    for tag in ("disabled", "remote_enrollment", "port", "use_source_ip", "use_password"):
        if len(auth_node.findall(tag)) > 1:
            raise ValueError(f"authentication block has duplicate <{tag}> values")
    if len(auth_node.findall("force")) > 1:
        raise ValueError("authentication block has duplicate <force> blocks")
    block = _auth_block(text)
    indent = block.group("indent") + "  "
    body = block.group("body")
    for tag, value in (
        ("disabled", "no"),
        ("remote_enrollment", "yes"),
        ("port", "1515"),
        ("use_source_ip", "yes"),
        ("use_password", "no"),
    ):
        body = _set_scalar(body, indent, tag, value)
    body = _disable_replacement(body, indent)
    result = text[: block.start("body")] + body + text[block.end("body") :]
    try:
        updated_roots = _parse_config_roots(result)
    except ValueError as exc:
        raise ValueError("enrollment update produced invalid Wazuh XML") from exc
    updated_auth_nodes = [node for root in updated_roots for node in root.findall("auth")]
    if len(updated_auth_nodes) != 1:
        raise ValueError("updated configuration lost the <auth> block")
    auth = updated_auth_nodes[0]
    expected = {
        "disabled": "no",
        "remote_enrollment": "yes",
        "port": "1515",
        "use_source_ip": "yes",
        "use_password": "no",
    }
    for tag, value in expected.items():
        node = auth.find(tag)
        if len(auth.findall(tag)) != 1 or node is None or (node.text or "").strip() != value:
            raise ValueError(f"updated authentication setting <{tag}> did not validate")
    force = auth.find("force")
    if len(auth.findall("force")) != 1 or force is None or force.findtext("enabled", "").strip() != "no":
        raise ValueError("agent replacement was not disabled")
    return result


def _write_atomic(path: Path, content: str) -> None:
    original = path.stat()
    fd, temporary = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
        os.chmod(temporary, stat.S_IMODE(original.st_mode))
        if hasattr(os, "chown"):
            os.chown(temporary, original.st_uid, original.st_gid)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("ossec_config", type=Path)
    args = parser.parse_args()
    original = args.ossec_config.read_text(encoding="utf-8")
    updated = enable_host_only_enrollment(original)
    if args.apply and updated != original:
        _write_atomic(args.ossec_config, updated)
    mode = "applied" if args.apply else "validated"
    print(
        f"WAZUH_ENROLLMENT_CONFIG mode={mode} port=1515 source_ip_required=true "
        "shared_password=false duplicate_replacement=false"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
