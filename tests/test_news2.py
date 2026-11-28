import pytest
from tahwil.functions import calculate_NEWS2


def _base_kwargs() -> dict:
    """
    Return baseline normal vital signs yielding a score of 0 for isolated boundary testing.
    """
    # قيم طبيعية أساسية تعطي 0 نقطة لعزل تأثير كل حد فاصل
    return {
        "heart_rate": 70,
        "oxygen_saturation": 98,
        "temperature": 37.0,
        "systolic_bp": 120,
        "respiratory_rate": 16,
        "consciousness": "A",
        "on_oxygen": False,
    }


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حدود معدل التنفس (الحد والقيمة التي تتجاوزه مباشرة)
        (8, 3),
        (9, 1),
        (11, 1),
        (12, 0),
        (20, 0),
        (21, 2),
        (24, 2),
        (25, 3),
    ],
)
def test_respiratory_rate_boundaries(value: int, expected_score: int) -> None:
    """
    Verify every RCP NEWS2 boundary for respiratory rate (edge and just across).
    """
    # اختبار الحد الفاصل وقيمته المجاورة لمعدل التنفس
    kwargs = _base_kwargs()
    kwargs["respiratory_rate"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["respiratory_rate"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حدود تشبع الأكسجين SpO2 Scale 1
        (91, 3),
        (92, 2),
        (93, 2),
        (94, 1),
        (95, 1),
        (96, 0),
    ],
)
def test_oxygen_saturation_boundaries(value: int, expected_score: int) -> None:
    """
    Verify every RCP NEWS2 boundary for SpO2 Scale 1 (edge and just across).
    """
    # اختبار الحد الفاصل وقيمته المجاورة لتشبع الأكسجين
    kwargs = _base_kwargs()
    kwargs["oxygen_saturation"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["oxygen_saturation"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حدود ضغط الدم الانقباضي Systolic BP
        (90, 3),
        (91, 2),
        (100, 2),
        (101, 1),
        (110, 1),
        (111, 0),
        (219, 0),
        (220, 3),
    ],
)
def test_systolic_bp_boundaries(value: int, expected_score: int) -> None:
    """
    Verify every RCP NEWS2 boundary for systolic blood pressure (edge and just across).
    """
    # اختبار الحد الفاصل وقيمته المجاورة لضغط الدم الانقباضي
    kwargs = _base_kwargs()
    kwargs["systolic_bp"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["systolic_bp"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حدود نبضات القلب Heart Rate / Pulse
        (40, 3),
        (41, 1),
        (50, 1),
        (51, 0),
        (90, 0),
        (91, 1),
        (110, 1),
        (111, 2),
        (130, 2),
        (131, 3),
    ],
)
def test_heart_rate_boundaries(value: int, expected_score: int) -> None:
    """
    Verify every RCP NEWS2 boundary for pulse/heart rate (edge and just across).
    """
    # اختبار الحد الفاصل وقيمته المجاورة لنبضات القلب
    kwargs = _base_kwargs()
    kwargs["heart_rate"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["heart_rate"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حدود درجة الحرارة Temperature (°C)
        (35.0, 3),
        (35.1, 1),
        (36.0, 1),
        (36.1, 0),
        (38.0, 0),
        (38.1, 1),
        (39.0, 1),
        (39.1, 2),
    ],
)
def test_temperature_boundaries(value: float, expected_score: int) -> None:
    """
    Verify every RCP NEWS2 boundary for body temperature (edge and just across).
    """
    # اختبار الحد الفاصل وقيمته المجاورة لدرجة الحرارة
    kwargs = _base_kwargs()
    kwargs["temperature"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["temperature"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # حالة الوعي الطبيعي مقابل حالات اضطراب الوعي
        ("A", 0),
        ("C", 3),
        ("V", 3),
        ("P", 3),
        ("U", 3),
    ],
)
def test_consciousness_boundaries(value: str, expected_score: int) -> None:
    """
    Verify consciousness scoring for Alert vs impaired ACVPU states.
    """
    # التحقق من نقاط مستوى الوعي
    kwargs = _base_kwargs()
    kwargs["consciousness"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["consciousness"] == expected_score


@pytest.mark.parametrize(
    "value, expected_score",
    [
        # وجود أكسجين إضافي مقابل عدم وجوده
        (False, 0),
        (True, 2),
    ],
)
def test_supplemental_oxygen_boundaries(value: bool, expected_score: int) -> None:
    """
    Verify supplemental oxygen scoring (0 without oxygen, 2 with supplemental oxygen).
    """
    # التحقق من نقاط الأكسجين الإضافي
    kwargs = _base_kwargs()
    kwargs["on_oxygen"] = value
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["supplemental_oxygen"] == expected_score


@pytest.mark.parametrize(
    "temperature, expected_score",
    [
        (35.05, 1),
        (36.05, 0),
        (38.05, 1),
        (39.05, 2),
    ],
)
def test_temperature_decimal_values_have_no_gaps(temperature: float, expected_score: int) -> None:
    """Verify decimal temperatures between integer tenths do not fall through gaps."""
    kwargs = _base_kwargs()
    kwargs["temperature"] = temperature
    result = calculate_NEWS2(**kwargs)
    assert result["component_scores"]["temperature"] == expected_score


def test_single_parameter_three_triggers_low_medium_risk() -> None:
    """A single 3-point parameter must trigger Low-Medium risk even when total < 5."""
    kwargs = _base_kwargs()
    kwargs["heart_rate"] = 131
    result = calculate_NEWS2(**kwargs)
    assert result["total_score"] == 3
    assert result["single_parameter_3_alert"] is True
    assert result["risk_level"] == "Low-Medium"


def test_aggregate_risk_levels_and_critical_case() -> None:
    """Verify dict return type, Low/Medium/High thresholds, and critical case scoring 14."""
    normal = calculate_NEWS2(**_base_kwargs())
    assert isinstance(normal, dict)
    assert normal["total_score"] == 0
    assert normal["risk_level"] == "Low"

    medium = calculate_NEWS2(**{**_base_kwargs(), "on_oxygen": True, "heart_rate": 115, "respiratory_rate": 10})
    assert medium["total_score"] == 5
    assert medium["risk_level"] == "Medium"

    critical = calculate_NEWS2(
        heart_rate=120,
        oxygen_saturation=88,
        temperature=38.2,
        systolic_bp=95,
        respiratory_rate=26,
        consciousness="V",
    )
    assert critical["total_score"] == 14
    assert critical["risk_level"] == "High"


@pytest.mark.parametrize(
    "bad_override",
    [
        {"consciousness": "X"},
        {"consciousness": ""},
        {"heart_rate": 500},
        {"heart_rate": True},
        {"oxygen_saturation": 105},
        {"temperature": 10.0},
        {"systolic_bp": 5},
        {"respiratory_rate": 0},
    ],
)
def test_invalid_inputs_raise_value_error(bad_override: dict) -> None:
    """Impossible vital signs and invalid consciousness codes must be rejected."""
    kwargs = {**_base_kwargs(), **bad_override}
    with pytest.raises(ValueError):
        calculate_NEWS2(**kwargs)
