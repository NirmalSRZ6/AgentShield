"""Export reproducible first-request decisions, never operator data or audit history."""

import json
import sys
from pathlib import Path

from app.db import initial
from app.policy import MATRIX, evaluate
from app.simulation import CASES

TARGET = Path(__file__).resolve().parents[1] / "frontend/demo/catalog.json"
FIELDS = ("rule", "weight", "category", "explanation", "remediation")


def catalog():
    rows = []
    for role in MATRIX:
        agent = {"name": "Atlas", "id": "fixture", "role": role, "active": True}
        for key, case in CASES.items():
            result = evaluate(initial(), [], agent, key)
            rows.append(
                {
                    "role": role,
                    "scenario": key,
                    "decision": result["decision"],
                    "score": result["score"],
                    "reason": result["reason"],
                    "findings": [{k: f[k] for k in FIELDS} for f in result["findings"]],
                }
            )
    return {"cases": CASES, "rows": rows}


if __name__ == "__main__":
    rendered = json.dumps(catalog(), indent=2, ensure_ascii=False) + "\n"
    if sys.argv[1:] == ["--check"]:
        if TARGET.read_text(encoding="utf-8") != rendered:
            raise SystemExit("Regenerate the catalog with python backend/demo_catalog.py")
    elif not sys.argv[1:]:
        TARGET.write_text(rendered, encoding="utf-8", newline="\n")
    else:
        raise SystemExit("Expected no arguments or --check")
