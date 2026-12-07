from app.agents.base import StructuredAgent
from app.schemas.engineering import IndependentReview


class VerificationAgent(StructuredAgent):
    role, schema = "verification", IndependentReview


def evaluate_evidence(results: dict, review: dict) -> dict:
    weights = {"compile": 20, "existing_tests": 30, "regression_tests": 25, "lint": 10}
    signals, earned, available, blockers = [], 0, 0, []
    for category, weight in weights.items():
        result = results.get(category, {})
        exists = result.get("status") not in (None, "unavailable")
        if "tests" in category:
            counts = result.get("counts")
            exists = exists and bool(counts and counts["passed"] + counts["failed"] > 0)
        passed = exists and result.get("exit_code") == 0 and result.get("status") == "passed"
        if exists:
            available += weight
            earned += weight if passed else 0
        if category != "lint" and not passed:
            blockers.append(f"{category}: required passing evidence is missing or failed")
        signals.append(
            {
                "category": category,
                "available": bool(exists),
                "passed": bool(passed),
                "weight": weight,
            }
        )
    baseline = results.get("baseline_regression", {})
    counts = baseline.get("counts") or {}
    if not counts.get("failed"):
        blockers.append("Focused regression tests did not reproduce the original defect")
    baseline_cases = results.get("baseline_existing", {}).get("counts") or {}
    passing_names = {
        case["name"] for case in baseline_cases.get("cases", []) if case["status"] == "passed"
    }
    patched_cases = results.get("existing_tests", {}).get("counts") or {}
    patched_names = {
        case["name"] for case in patched_cases.get("cases", []) if case["status"] == "passed"
    }
    if not passing_names.issubset(patched_names):
        blockers.append("An originally passing test disappeared or regressed")
    if review.get("recommendation") != "accept" or review.get("critical_security_issue"):
        blockers.append("Independent review did not accept the patch")
    signals.append(
        {"category": "requirement_coverage", "available": False, "passed": False, "weight": 15}
    )
    return {
        "status": "verified" if not blockers else "rejected",
        "confidence_score": round(100 * earned / available, 1) if available else None,
        "earned_points": earned,
        "available_weight": available,
        "complete_score": False,
        "scoring_note": (
            "Normalized over actual available evidence. Requirement coverage "
            "has no numeric test mapping and is unscored."
        ),
        "signals": signals,
        "blockers": blockers,
        "independent_review": review,
    }
