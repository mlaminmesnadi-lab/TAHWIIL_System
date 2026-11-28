import json
import pytest
from tahwil.functions import load_and_validate_hospitals, select_best_hospital


@pytest.fixture
def valid_hospitals_data() -> list[dict]:
    """Prepare valid synthetic hospital data for routing and validation tests."""
    return [
        {
            "hospital_id": "H-01",
            "name": "Tebessa hospital",
            "city": "Tébessa",
            "transfer_time_minutes": 15,
            "departments": {
                "ICU": {"available_beds": 0},
                "Emergency": {"available_beds": 5},
            },
            "updated_at": "2026-11-03T08:00:00Z",
        },
        {
            "hospital_id": "H-02",
            "name": "Annaba University Hospital",
            "city": "Annaba",
            "transfer_time_minutes": 120,
            "departments": {
                "ICU": {"available_beds": 3},
                "Emergency": {"available_beds": 10},
            },
            "updated_at": "2026-11-03T07:30:00Z",
        },
        {
            "hospital_id": "H-03",
            "name": "Souk Ahras hospital",
            "city": "Souk Ahras",
            "transfer_time_minutes": 45,
            "departments": {
                "ICU": {"available_beds": 2},
                "Emergency": {"available_beds": 4},
            },
            "updated_at": "2026-11-03T06:15:00Z",
        },
    ]


def test_select_best_hospital_success(valid_hospitals_data: list[dict]) -> None:
    """Select the hospital with available ICU beds and shortest transport time."""
    result = select_best_hospital("ICU", valid_hospitals_data)

    assert result["status"] == "success"
    assert result["selected_hospital"] == "Souk Ahras hospital"
    assert result["transfer_time_minutes"] == 45
    assert result["available_beds"] == 2


def test_select_best_hospital_tie_breaks_by_more_beds(valid_hospitals_data: list[dict]) -> None:
    """When transport times are equal, prefer the hospital with more available beds."""
    valid_hospitals_data[1]["transfer_time_minutes"] = 45  # 3 ICU beds vs Souk Ahras's 2
    result = select_best_hospital("ICU", valid_hospitals_data)

    assert result["status"] == "success"
    assert result["selected_hospital"] == "Annaba University Hospital"
    assert result["available_beds"] == 3


def test_select_hospital_specialty_missing(valid_hospitals_data: list[dict]) -> None:
    """Return structured not_found dict when no hospital offers the requested specialty."""
    result = select_best_hospital("Pediatrics", valid_hospitals_data)
    assert result == {"status": "not_found"}


def test_select_hospital_all_full(valid_hospitals_data: list[dict]) -> None:
    """Return structured not_found dict when all matching departments have 0 beds."""
    for hospital in valid_hospitals_data:
        if "ICU" in hospital["departments"]:
            hospital["departments"]["ICU"]["available_beds"] = 0

    result = select_best_hospital("ICU", valid_hospitals_data)
    assert result == {"status": "not_found"}


def test_select_best_hospital_loads_default_data() -> None:
    """Calling select_best_hospital without hospitals_data reads the default source."""
    result = select_best_hospital("ICU")
    assert result["status"] == "success"
    assert result["available_beds"] > 0


def test_validation_valid_file(tmp_path, valid_hospitals_data: list[dict]) -> None:
    """Valid hospital JSON file loads and passes validation."""
    file_path = tmp_path / "valid_hospitals.json"
    file_path.write_text(json.dumps(valid_hospitals_data), encoding="utf-8")

    loaded = load_and_validate_hospitals(str(file_path))
    assert len(loaded) == 3
    assert loaded[0]["hospital_id"] == "H-01"


def test_validation_missing_file(tmp_path) -> None:
    """Missing JSON file raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError):
        load_and_validate_hospitals(str(tmp_path / "does_not_exist.json"))


def test_validation_corrupted_json(tmp_path) -> None:
    """Malformed JSON file raises ValueError."""
    file_path = tmp_path / "corrupted.json"
    file_path.write_text("{bad json...", encoding="utf-8")

    with pytest.raises(ValueError):
        load_and_validate_hospitals(str(file_path))


def test_validation_missing_field(tmp_path) -> None:
    """Hospital record missing mandatory fields raises ValueError."""
    corrupted_data = [
        {
            "hospital_id": "H-99",
            "name": "Hospital with missing fields",
            "departments": {"ICU": {"available_beds": 2}},
            "updated_at": "2026-11-03T00:00:00Z",
        }
    ]
    file_path = tmp_path / "missing_fields.json"
    file_path.write_text(json.dumps(corrupted_data), encoding="utf-8")

    with pytest.raises(ValueError):
        load_and_validate_hospitals(str(file_path))


def test_validation_negative_beds(tmp_path) -> None:
    """Negative available_beds raises ValueError."""
    corrupted_data = [
        {
            "hospital_id": "H-100",
            "name": "Negative hospital",
            "city": "Tébessa",
            "transfer_time_minutes": 10,
            "departments": {"ICU": {"available_beds": -3}},
            "updated_at": "2026-11-03T00:00:00Z",
        }
    ]
    file_path = tmp_path / "negative_beds.json"
    file_path.write_text(json.dumps(corrupted_data), encoding="utf-8")

    with pytest.raises(ValueError):
        load_and_validate_hospitals(str(file_path))


def test_validation_negative_transit_time(tmp_path) -> None:
    """Negative transfer_time_minutes raises ValueError."""
    corrupted_data = [
        {
            "hospital_id": "H-101",
            "name": "Negative transit hospital",
            "city": "Tébessa",
            "transfer_time_minutes": -5,
            "departments": {"ICU": {"available_beds": 2}},
            "updated_at": "2026-11-03T00:00:00Z",
        }
    ]
    file_path = tmp_path / "negative_transit.json"
    file_path.write_text(json.dumps(corrupted_data), encoding="utf-8")

    with pytest.raises(ValueError):
        load_and_validate_hospitals(str(file_path))
