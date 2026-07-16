import csv
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]


def load_summary() -> dict[tuple[str, str], dict[str, str]]:
    with (ROOT / "results" / "summary.csv").open(encoding="utf-8", newline="") as handle:
        return {
            (row["model"], row["language"]): row
            for row in csv.DictReader(handle)
        }


def test_recommendation_policy_references_real_evidence() -> None:
    policy = yaml.safe_load((ROOT / "configs" / "recommendations.yaml").read_text())
    summary = load_summary()

    assert policy["policy_status"] == "not_production_approved"
    assert set(policy["routes"]) == {"en", "ar", "hi"}
    for language, route in policy["routes"].items():
        pair = tuple(route["evidence_pair"])
        assert pair in summary
        assert pair[1] == language
        assert route["selected_model"] == pair[0]
        assert route["production_status"] == "blocked"
        assert "human_mos_pending" in route["blockers"]


def test_recommendation_blockers_match_saved_target_status() -> None:
    policy = yaml.safe_load((ROOT / "configs" / "recommendations.yaml").read_text())
    summary = load_summary()
    status_to_blocker = {
        "latency_target_status": "latency_target_failed",
        "rtf_target_status": "rtf_target_failed",
        "wer_target_status": "wer_target_failed",
    }

    for route in policy["routes"].values():
        row = summary[tuple(route["evidence_pair"])]
        for status_field, blocker in status_to_blocker.items():
            if row[status_field] == "fail":
                assert blocker in route["blockers"]

        commercial = route.get("commercial_candidate")
        if commercial:
            candidate_row = summary[tuple(commercial["evidence_pair"])]
            assert commercial["production_status"] == "blocked"
            for status_field, blocker in status_to_blocker.items():
                if candidate_row[status_field] == "fail":
                    assert blocker in commercial["blockers"]
