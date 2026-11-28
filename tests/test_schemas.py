import pytest
from pydantic import ValidationError

from tahwil.functions import calculate_NEWS2, select_best_hospital
from tahwil.schemas import (
    HospitalSelectionOutput,
    NEWS2Output,
    PatientTransferInput,
)


def _valid_patient_payload() -> dict:
    return {
        "patient_id": "P-99887",
        "vitals": {
            "respiratory_rate": 26,
            "spo2": 88,
            "spo2_scale": 1,
            "on_oxygen": True,
            "systolic_bp": 95,
            "heart_rate": 125,
            "consciousness": "V",
            "temperature": 39.1,
        },
        "sbar_context": {
            "situation": "Acute shortness of breath and hypoxemia.",
            "background": "History of chronic respiratory disease.",
            "assessment": "Critical condition requiring urgent ICU care.",
            "recommendation": "Immediate ICU transfer.",
        },
        "required_specialty": "ICU",
    }


def test_valid_patient_transfer_input_parses() -> None:
    record = PatientTransferInput.model_validate(_valid_patient_payload())
    assert record.patient_id == "P-99887"
    assert record.vitals.on_oxygen is True
    assert record.vitals.consciousness == "V"


@pytest.mark.parametrize(
    "bad_vitals",
    [
        {"consciousness": "Z"},
        {"spo2": 120},
        {"heart_rate": -5},
        {"temperature": 60.0},
    ],
)
def test_invalid_vitals_rejected_by_pydantic(bad_vitals: dict) -> None:
    payload = _valid_patient_payload()
    payload["vitals"].update(bad_vitals)
    with pytest.raises(ValidationError):
        PatientTransferInput.model_validate(payload)


def test_tool_outputs_match_pydantic_output_schemas() -> None:
    news2_raw = calculate_NEWS2(
        heart_rate=125,
        oxygen_saturation=88,
        temperature=39.1,
        systolic_bp=95,
        respiratory_rate=26,
        consciousness="V",
        on_oxygen=True,
    )
    news2 = NEWS2Output.model_validate(news2_raw)
    assert news2.risk_level == "High"

    found = HospitalSelectionOutput.model_validate(select_best_hospital("ICU"))
    assert found.status == "success"
    assert found.selected_hospital is not None

    missing = HospitalSelectionOutput.model_validate(select_best_hospital("Neurosurgery"))
    assert missing.status == "not_found"
    assert missing.selected_hospital is None
