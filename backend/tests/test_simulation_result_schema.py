from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.simulations import SimulationResultInput


@pytest.mark.parametrize("detected", [True, False])
def test_manual_result_requires_an_observed_outcome_and_notes(detected: bool) -> None:
    result = SimulationResultInput(
        evidence_source="manual",
        detected=detected,
        notes="Observed directly by the operator.",
    )
    assert result.detected is detected
    assert result.detection_latency_ms is None
    assert result.notification_latency_ms is None


@pytest.mark.parametrize(
    "payload",
    [
        {"evidence_source": "manual", "notes": "Observed directly."},
        {"evidence_source": "manual", "detected": True},
        {"evidence_source": "manual", "detected": True, "notes": "   "},
        {
            "evidence_source": "manual",
            "detected": True,
            "notes": "Observed directly.",
            "detection_latency_ms": 250,
        },
        {
            "evidence_source": "manual",
            "detected": True,
            "notes": "Observed directly.",
            "notification_latency_ms": 250,
        },
    ],
)
def test_manual_result_rejects_missing_observation_or_unsupported_latency(payload: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        SimulationResultInput.model_validate(payload)


def test_unknown_and_correlated_result_contracts_remain_intact() -> None:
    assert SimulationResultInput(evidence_source="unknown").detected is None
    assert SimulationResultInput(evidence_source="correlated_alert", detected=True).detected is True
    with pytest.raises(ValidationError):
        SimulationResultInput(evidence_source="unknown", detected=True)
    with pytest.raises(ValidationError):
        SimulationResultInput(evidence_source="correlated_alert", detected=False)
