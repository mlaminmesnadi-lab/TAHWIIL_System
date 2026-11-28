"""Pydantic input and output schemas for TAHWIL patient transfer records."""

from typing import Literal
from pydantic import BaseModel, Field


class Vitals(BaseModel):
    """Patient vital signs used to compute NEWS2 deterministically in code."""

    respiratory_rate: int = Field(..., ge=1, le=100, description="Breaths per minute")
    spo2: int = Field(..., ge=0, le=100, description="Oxygen saturation (%)")
    spo2_scale: Literal[1, 2] = Field(default=1, description="NEWS2 SpO2 scale (default 1)")
    on_oxygen: bool = Field(default=False, description="True if receiving supplemental oxygen")
    systolic_bp: int = Field(..., ge=20, le=300, description="Systolic blood pressure (mmHg)")
    heart_rate: int = Field(..., ge=10, le=300, description="Pulse / heart rate (bpm)")
    consciousness: Literal["A", "C", "V", "P", "U"] = Field(..., description="ACVPU consciousness state")
    temperature: float = Field(..., ge=20.0, le=45.0, description="Body temperature (°C)")


class SBARContext(BaseModel):
    """Structured clinical handover summary (Situation, Background, Assessment, Recommendation)."""

    situation: str = Field(..., min_length=1)
    background: str = Field(..., min_length=1)
    assessment: str = Field(..., min_length=1)
    recommendation: str = Field(..., min_length=1)


class PatientTransferInput(BaseModel):
    """Complete referring patient input payload."""

    patient_id: str = Field(..., min_length=1)
    vitals: Vitals
    sbar_context: SBARContext
    required_specialty: str = Field(..., min_length=1)


class NEWS2Output(BaseModel):
    """Structured output returned by calculate_NEWS2."""

    total_score: int = Field(..., ge=0)
    risk_level: Literal["Low", "Low-Medium", "Medium", "High"]
    clinical_response: str
    single_parameter_3_alert: bool
    component_scores: dict[str, int]


class HospitalSelectionOutput(BaseModel):
    """Structured output returned by select_best_hospital."""

    status: Literal["success", "not_found"]
    selected_hospital: str | None = None
    city: str | None = None
    ward: str | None = None
    available_beds: int | None = Field(default=None, ge=0)
    transfer_time_minutes: int | None = Field(default=None, ge=0)
    updated_at: str | None = None
