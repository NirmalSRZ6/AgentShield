import json

from app.policy import MATRIX
from app.simulation import CASES
from demo_catalog import TARGET, catalog


def test_static_demo_matches_all_first_request_decisions():
    data = json.loads(TARGET.read_text(encoding="utf-8"))
    assert data == catalog()
    pairs = [(row["role"], row["scenario"]) for row in data["rows"]]
    assert len(pairs) == len(set(pairs)) == len(MATRIX) * len(CASES)
    for row in data["rows"]:
        assert set(row) == {"role", "scenario", "decision", "score", "reason", "findings"}
        for finding in row["findings"]:
            assert set(finding) == {"rule", "weight", "category", "explanation", "remediation"}
