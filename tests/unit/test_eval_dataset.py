import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_eval_dataset_has_at_least_30_cases_and_categories():
    payload = json.loads((ROOT / "scripts/data/support_eval_v1.json").read_text(encoding="utf-8"))
    cases = payload["cases"]
    assert len(cases) >= 30
    cats = {c["category"] for c in cases}
    assert {"normal", "ambiguous", "adversarial", "failure"} <= cats
    names = [c["name"] for c in cases]
    assert len(names) == len(set(names))
