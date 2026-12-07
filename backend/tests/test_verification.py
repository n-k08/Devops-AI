import pytest
from fastapi import HTTPException

from app.agents.verification import evaluate_evidence
from app.debugging.patch_validator import validate_and_diff
from app.schemas.engineering import Repair


def actual_result(passed=True, name="test_case"):
    return {
        "status": "passed" if passed else "failed",
        "exit_code": 0 if passed else 1,
        "counts": {
            "passed": int(passed),
            "failed": int(not passed),
            "skipped": 0,
            "cases": [{"name": name, "status": "passed" if passed else "failed"}],
        },
    }


def test_verifier_never_accepts_missing_evidence_or_hard_failures():
    review = {"recommendation": "accept", "critical_security_issue": False}
    empty = evaluate_evidence({}, review)
    assert empty["status"] == "rejected" and empty["confidence_score"] is None
    evidence = {
        name: actual_result() for name in ("compile", "lint", "existing_tests", "regression_tests")
    }
    evidence["baseline_existing"] = actual_result()
    evidence["baseline_regression"] = actual_result(False)
    good = evaluate_evidence(evidence, review)
    assert good["status"] == "verified" and good["available_weight"] == 85
    assert good["complete_score"] is False
    evidence["compile"] = actual_result(False)
    assert evaluate_evidence(evidence, review)["status"] == "rejected"
    evidence["compile"] = actual_result()
    assert (
        evaluate_evidence(evidence, {**review, "critical_security_issue": True})["status"]
        == "rejected"
    )
    evidence["existing_tests"] = actual_result(name="different_test")
    assert evaluate_evidence(evidence, review)["status"] == "rejected"


def test_patch_cannot_edit_tests_or_escape_and_must_match_original():
    original = {"calc.py": {"source": "x = 1\n"}, "test_calc.py": {"source": "assert True\n"}}
    change = {"path": "calc.py", "before": "x = 1\n", "after": "x = 2\n", "explanation": "Fixture"}
    repair = Repair(changes=[change], explanation="Fixture", risks=[])
    diff, digest = validate_and_diff(repair, original)
    assert "--- a/calc.py" in diff and len(digest) == 64
    for bad in [
        {**change, "path": "../outside.py"},
        {**change, "before": "wrong"},
        {**change, "path": "test_calc.py", "before": "assert True\n"},
    ]:
        with pytest.raises((ValueError, HTTPException)):
            validate_and_diff(Repair(changes=[bad], explanation="Fixture", risks=[]), original)
