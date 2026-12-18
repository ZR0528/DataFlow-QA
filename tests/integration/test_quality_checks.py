import pytest

from dataflow_qa.checks import run_all_checks
from dataflow_qa.defects import inject_defect
from dataflow_qa.etl import full_sync


def _by_code(settings):
    return {result.code: result for result in run_all_checks(settings)}


def test_clean_data_passes_all_six_checks(clean_target):
    results = run_all_checks(clean_target)

    assert len(results) == 6
    assert all(result.passed for result in results)
    assert all(result.violation_count == 0 for result in results)


@pytest.mark.parametrize(
    "defect, expected_check",
    [
        ("duplicate", "unique_order_no"),
        ("null", "required_fields"),
        ("negative", "valid_values"),
        ("orphan", "referential_integrity"),
        ("missing", "row_count"),
    ],
)
def test_each_defect_is_detected_and_injection_is_idempotent(
    clean_target, defect, expected_check
):
    inject_defect(clean_target, defect)
    first_results = _by_code(clean_target)
    inject_defect(clean_target, defect)
    second_results = _by_code(clean_target)

    first = first_results[expected_check]
    second = second_results[expected_check]
    assert not first.passed
    assert first.violation_count > 0
    assert first.examples
    assert first.locator_sql
    assert second.violation_count == first.violation_count


def test_full_sync_recovers_clean_target(clean_target):
    inject_defect(clean_target, "missing")
    assert not _by_code(clean_target)["row_count"].passed

    full_sync(clean_target)

    assert all(result.passed for result in run_all_checks(clean_target))
