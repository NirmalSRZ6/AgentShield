"""Static, inert review. Never return supplied values, paths, names or command strings."""

import json
import re

from fastapi import HTTPException
from pydantic import Field

from .simulation import Input


class ConfigText(Input):
    text: str = Field(min_length=2, max_length=32768)


def unique(items):
    obj = dict(items)
    if len(items) != len(obj):
        raise ValueError()
    return obj


def reject(_):
    raise ValueError()


def review(raw):
    try:
        if len(raw.encode()) > 32768:
            raise ValueError()
        servers = json.loads(raw, object_pairs_hook=unique, parse_constant=reject)["mcpServers"]
        if not isinstance(servers, dict) or not 1 <= len(servers) <= 24:
            raise ValueError()
        findings = []
        for i, (name, cfg) in enumerate(servers.items(), 1):
            if not name or not isinstance(cfg, dict):
                raise ValueError()

            def flag(category, level, fix):
                findings.append(
                    dict(server=i, category=category, severity=level, remediation=fix)
                )

            permissions = cfg.get("permissions", [])
            tools = cfg.get("allowedTools", [])
            if not all(
                isinstance(v, list) and all(isinstance(s, str) for s in v)
                for v in [permissions, tools]
            ):
                raise ValueError()
            if set(permissions) - {"read:sample", "search:inventory"}:
                flag(
                    "Excessive permissions",
                    "High",
                    "Restrict permissions to sample reads and inventory searches.",
                )
            if set(tools) - {"read_document", "search_database"}:
                flag(
                    "Unnecessary tool access",
                    "High",
                    "Keep only the tools required by the training profile.",
                )
            if (
                not permissions
                or not tools
                or not cfg.get("allowedRoots")
                or not isinstance(cfg.get("allowedRoots"), list)
            ):
                flag(
                    "Missing restrictions",
                    "Medium",
                    "Define narrow permissions, tool and root allowlists.",
                )
            elif cfg["allowedRoots"] != ["synthetic"]:
                flag("Broad roots", "High", "Use only the synthetic fixture root.")
            if cfg.get("requireApproval") is not True or any(
                k in cfg for k in ("command", "args", "url", "autoApprove")
            ):
                flag(
                    "Insecure defaults",
                    "High",
                    "Remove launch and network options. Require manual approval.",
                )
            if re.search(
                r"(?i)password|api.?key|secret|token|authorization|bearer|credential|env|@|headers",
                json.dumps(cfg),
            ):
                flag(
                    "Potential sensitive data",
                    "Critical",
                    "Remove embedded values. Use synthetic markers only.",
                )
        return {"servers": len(servers), "findings": findings}
    except (ValueError, KeyError, TypeError, RecursionError):
        raise HTTPException(
            422, "Invalid synthetic MCP JSON. Check limits and mcpServers structure."
        ) from None
