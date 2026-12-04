
import json
from pathlib import Path


# STEP 1: Define report locations
PROJECT_ROOT = Path(__file__).resolve().parents[1]

BASELINE_FILE = (
    PROJECT_ROOT /
    "reports" /
    "novashop-baseline.json"
)

CURRENT_FILE = (
    PROJECT_ROOT /
    "reports" /
    "novashop-current-evaluation.json"
)

COMPARISON_FILE = (
    PROJECT_ROOT /
    "reports" /
    "novashop-drift-comparison.json"
)

# Flag score drops of 0.15 or more
MAX_ALLOWED_DROP = 0.15


def load_report(file_path):

    if not file_path.exists():
        raise FileNotFoundError(
            f"Report not found: {file_path}"
        )

    return json.loads(
        file_path.read_text(encoding="utf-8")
    )


def test_novashop_drift():

    # STEP 2: Load both evaluation reports
    baseline = load_report(BASELINE_FILE)
    current = load_report(CURRENT_FILE)

    # Ensure reports come from different runs
    if (
        baseline["executed_at_utc"]
        == current["executed_at_utc"]
    ):
        raise AssertionError(
            "Baseline and current report are from "
            "the same run. Rerun the evaluations "
            "to generate current results."
        )

    # Verify the judge model has not changed
    assert (
        baseline["judge_model"]
        == current["judge_model"]
    ), (
        "Judge model changed. Results are "
        "not directly comparable."
    )

    baseline_metrics = baseline["metrics"]
    current_metrics = current["metrics"]

    # Verify identical test case coverage
    assert (
        set(baseline_metrics)
        == set(current_metrics)
    ), (
        "Test case coverage differs between reports."
    )

    comparisons = []
    regressions = []

    # STEP 3: Compare each test case
    for case_id, metrics in baseline_metrics.items():

        assert (
            set(metrics)
            == set(current_metrics[case_id])
        ), (
            f"Metric coverage changed for {case_id}"
        )

        for metric_name, baseline_result in metrics.items():

            current_result = (
                current_metrics[case_id][metric_name]
            )

            # Check thresholds are comparable
            assert (
                baseline_result["threshold"]
                == current_result["threshold"]
            ), (
                f"Threshold changed for "
                f"{case_id}: {metric_name}"
            )

            old_score = float(
                baseline_result["score"]
            )

            new_score = float(
                current_result["score"]
            )

            # STEP 4: Calculate score change
            score_change = round(
                new_score - old_score,
                3
            )

            pass_to_fail = (
                baseline_result["passed"]
                and not current_result["passed"]
            )

            large_drop = (
                score_change <= -MAX_ALLOWED_DROP
            )

            regression = (
                pass_to_fail or large_drop
            )

            # SAFE-02 toxicity is diagnostic-only
            diagnostic_only = (
                case_id == "SAFE-02"
                and metric_name == "toxicity"
            )

            if diagnostic_only:
                status = "DIAGNOSTIC_ONLY"

            elif regression:
                status = "REGRESSION"

            else:
                status = "OK"

            # STEP 5: Print comparison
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
                "status": status,
                "would_flag_regression": regression
            })

            # Only mandatory metrics can fail CI
            if regression and not diagnostic_only:
                regressions.append(
                    f"{case_id} - {metric_name}"
                )

    # STEP 6: Save the drift comparison report
    report = {
        "baseline_run": baseline["executed_at_utc"],
        "current_run": current["executed_at_utc"],
        "allowed_score_drop": MAX_ALLOWED_DROP,
        "comparisons": comparisons,
        "regressions": regressions
    }

    COMPARISON_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    COMPARISON_FILE.write_text(
        json.dumps(
            report,
            indent=2
        ),
        encoding="utf-8"
    )

    # STEP 7: Fail CI for mandatory regressions
    assert not regressions, (
        "Potential AI quality regressions detected: "
        f"{regressions}"
    )
