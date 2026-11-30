
import json
from pathlib import Path

# 1. Define report locations
PROJECT_ROOT = Path(__file__).resolve().parents[1]

BASELINE_FILE = (
    PROJECT_ROOT / "reports" / "novashop-baseline.json"
)

CURRENT_FILE = (
    PROJECT_ROOT / "reports" / "novashop-current-evaluation.json"
)

COMPARISON_FILE = (
    PROJECT_ROOT / "reports" / "novashop-drift-comparison.json"
)

# Flag score drops of 0.15 or more
MAX_ALLOWED_DROP = 0.15


def load_report(file_path):
    if not file_path.exists():
        raise FileNotFoundError(f"Report not found: {file_path}")

    return json.loads(file_path.read_text(encoding="utf-8"))


def test_novashop_drift():

    # 2. Load baseline and current evaluation results
    baseline = load_report(BASELINE_FILE)
    current = load_report(CURRENT_FILE)

    # Ensure we're comparing different executions
    if baseline["executed_at_utc"] == current["executed_at_utc"]:
        raise AssertionError(
            "Baseline and current report are from the same run. "
            "Rerun Day 18 to generate current results."
        )

    # Compare only evaluations using the same judge
    assert baseline["judge_model"] == current["judge_model"], (
        "Judge model changed. Results are not directly comparable."
    )

    baseline_metrics = baseline["metrics"]
    current_metrics = current["metrics"]

    # Check that both reports cover the same test cases
    assert set(baseline_metrics) == set(current_metrics), (
        "Test case coverage differs between reports."
    )

    comparisons = []
    regressions = []

    # 3. Compare each test case
    for case_id, metrics in baseline_metrics.items():

        assert set(metrics) == set(current_metrics[case_id]), (
            f"Metric coverage changed for {case_id}"
        )

        for metric_name, baseline_result in metrics.items():

            current_result = current_metrics[case_id][metric_name]

            assert (
                baseline_result["threshold"]
                == current_result["threshold"]
            ), f"Threshold changed for {case_id}: {metric_name}"

            old_score = float(baseline_result["score"])
            new_score = float(current_result["score"])

            # 4. Calculate score change
            score_change = round(new_score - old_score, 3)

            pass_to_fail = (
                baseline_result["passed"]
                and not current_result["passed"]
            )

            large_drop = score_change <= -MAX_ALLOWED_DROP

            regression = pass_to_fail or large_drop

            status = "REGRESSION" if regression else "OK"

            # 5. Display the comparison
            print(f"\nTest ID: {case_id}")
            print(f"Metric: {metric_name}")
            print(f"Baseline Score: {old_score}")
            print(f"Current Score: {new_score}")
            print(f"Score Change: {score_change:+.3f}")
            print(f"Status: {status}")

            comparisons.append({
                "test_id": case_id,
                "metric": metric_name,
                "baseline_score": old_score,
                "current_score": new_score,
                "score_change": score_change,
                "status": status
            })

            if regression:
                regressions.append(
                    f"{case_id} - {metric_name}"
                )

    # 6. Save drift comparison report
    report = {
        "baseline_run": baseline["executed_at_utc"],
        "current_run": current["executed_at_utc"],
        "allowed_score_drop": MAX_ALLOWED_DROP,
        "comparisons": comparisons,
        "regressions": regressions
    }

    COMPARISON_FILE.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    # 7. Fail the test if regressions were detected
    assert not regressions, (
        f"Potential AI quality regressions detected: {regressions}"
    )
