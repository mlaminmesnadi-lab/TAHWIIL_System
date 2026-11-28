from functions import simulate_baseline_phone_polling
from hospitals_db import HOSPITALS_DATABASE
from tahwil.functions import (
    DEFAULT_HOSPITALS_FILE,
    load_and_validate_hospitals,
    simulate_baseline_phone_polling,
)


def test_baseline_phone_polling_success() -> None:
    """Sequential phone calls skip full ICU at H-01 and succeed at H-02 (4 min calls + 120 min transit)."""
    result = simulate_baseline_phone_polling(HOSPITALS_DATABASE, "ICU")
    hospitals = load_and_validate_hospitals(DEFAULT_HOSPITALS_FILE)
    result = simulate_baseline_phone_polling(hospitals, "ICU")

    assert result["status"] == "Success"
    assert result["hospitals_checked"] == 2
    assert result["phone_calls_time_minutes"] == 4
    assert result["transfer_time_minutes"] == 120
    assert result["total_baseline_time_minutes"] == 124


def test_baseline_phone_polling_not_found() -> None:
    """When no hospital has the requested specialty, all hospitals are called and status is Not Found."""
    result = simulate_baseline_phone_polling(HOSPITALS_DATABASE, "Neurosurgery")
    hospitals = load_and_validate_hospitals(DEFAULT_HOSPITALS_FILE)
    result = simulate_baseline_phone_polling(hospitals, "Neurosurgery")

    assert result["status"] == "Not Found"
    assert result["hospitals_checked"] == len(HOSPITALS_DATABASE)
    assert result["total_baseline_time_minutes"] == len(HOSPITALS_DATABASE) * 2
    assert result["hospitals_checked"] == len(hospitals)
    assert result["total_baseline_time_minutes"] == len(hospitals) * 2
