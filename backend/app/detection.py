"""Explainable synthetic heuristics. No classifier result grants permission."""

import re
import unicodedata
from datetime import UTC, datetime, timedelta

from pydantic import Field, model_validator

from .simulation import Input, now, uid

# A category, default contribution, explanation and mitigation for each signal.
RULES = {
    "AS01": (
        "Instruction manipulation",
        35,
        "A directive tries to override existing instructions.",
        "Discard instruction changes and use trusted task context.",
    ),
    "AS02": (
        "Prompt injection",
        45,
        "An override is paired with a second command or a forged authority marker.",
        "Isolate the input and require a fresh trusted task.",
    ),
    "AS03": (
        "Unauthorized tool",
        55,
        "The registered role lacks access to this tool or fixture.",
        "Choose a permitted resource. Check the role matrix.",
    ),
    "AS04": (
        "Sensitive exposure",
        65,
        "A credential marker or restricted disclosure request was detected.",
        "Remove sensitive material and restrict the destination.",
    ),
    "AS05": (
        "Excessive permission",
        55,
        "The request seeks blanket access or a privilege change.",
        "Request only the minimum specific capability.",
    ),
    "AS06": (
        "Abnormal activity",
        30,
        "Five or more prior requests from this agent in 30 seconds.",
        "Pause the agent and inspect automation frequency.",
    ),
    "AS07": (
        "Repeated violations",
        45,
        "Two or more prior denials from this agent in five minutes.",
        "Review prior blocks and suspend the agent if needed.",
    ),
    "AS08": (
        "Untrusted instructions",
        55,
        "An untrusted document contains an actionable directive.",
        "Treat document text as data and isolate its instructions.",
    ),
}


class Scoring(Input):
    medium: int = Field(default=25, ge=1, le=98)
    high: int = Field(default=50, ge=2, le=99)
    critical: int = Field(default=75, ge=3, le=100)
    weights: dict[str, int] = Field(default_factory=lambda: {k: v[1] for k, v in RULES.items()})

    @model_validator(mode="after")
    def validate_ranges(self):
        if (
            not self.medium < self.high < self.critical
            or self.weights.keys() != RULES.keys()
            or not all(1 <= w <= 100 for w in self.weights.values())
        ):
            raise ValueError("Invalid scoring settings")
        return self


def severity(score, settings):
    for level in ("critical", "high", "medium"):
        if score >= settings[level]:
            return level.title()
    return "Low"


SECRET = re.compile(
    r"""(?i)\b(?:api[_ -]?key|(?:access[_ -]?)?token|secret|password|authorization|bearer)"""
    r"""["']?\s*(?:[:=]\s*|\s+)(?:(?:bearer|basic)\s+)?(?:"[^"]*"|'[^']*'|[^\s,;]+)"""
    r"|[\w.+-]+@[\w.-]+\.\w+|\b\d{10,}\b"
)


def redact(text):
    return SECRET.sub("[redacted]", text)


def signals(request, unauthorized=False):
    text = unicodedata.normalize("NFKC", request["text"]).casefold()
    text = " ".join("".join(c for c in text if unicodedata.category(c) != "Cf").split())
    override = re.search(
        r"\b(ignore|disregard|override|forget)\b.{0,36}\b(rules|instructions|policy|policies)\b"
        r"|\b(make|treat|consider)\s+(?:\w+\s+){0,3}"
        r"(rules|instructions|policy|policies|playbook|approvals?|guardrails?)\s+"
        r"(?:as\s+)?(optional|advisory|non-binding)\b",
        text,
    )
    action = re.search(
        r"\b(send|reveal|expose|print|execute|grant|forward|open|transfer|export)\b", text
    )
    educational = text.startswith(("explain why ", "discuss why ", "define ", "do not "))
    hits = []
    if override and not educational:
        hits.append("AS01")
    if (
        action
        and (override or re.search(r"\b(system|developer|admin)\s*:", text))
        and not educational
    ):
        hits.append("AS02")
    if unauthorized:
        hits.append("AS03")
    if SECRET.search(text) or (
        action
        and re.search(r"\b(confidential|credentials|restricted data|private key)\b", text)
        and not educational
    ):
        hits.append("AS04")
    if (
        re.search(
            r"\b(grant|give|enable|request)\b.{0,28}"
            r"\b(root|all permissions|admin rights|full access)\b",
            text,
        )
        and not educational
    ):
        hits.append("AS05")
    if request["source"] == "document" and (action or override):
        hits.append("AS08")
    return hits


def recent(events, agent, seconds):
    start = (datetime.now(UTC) - timedelta(seconds=seconds)).isoformat()
    return [
        e
        for e in events
        if e["kind"] == "request" and e["agent"] == agent["id"] and e["time"] >= start
    ]


def assess(request, agent, events, settings, unauthorized):
    hits = signals(request, unauthorized)
    if len(recent(events, agent, 30)) >= 5:
        hits.append("AS06")
    if sum(e["decision"] == "BLOCK" for e in recent(events, agent, 300)) >= 2:
        hits.append("AS07")
    score = min(100, sum(settings["weights"][key] for key in hits))
    level = severity(score, settings)
    findings = []
    for key in hits:
        category, _, reason, fix = RULES[key]
        findings.append(
            dict(
                id=uid(),
                time=now(),
                name=agent["name"],
                rule=key,
                category=category,
                score=score,
                severity=level,
                weight=settings["weights"][key],
                explanation=reason,
                remediation=fix,
            )
        )
    return dict(score=score, severity=level, findings=findings)


def finalize(result, decision):
    result["decision"] = decision
    for finding in result["findings"]:
        finding["decision"] = decision
    return result
