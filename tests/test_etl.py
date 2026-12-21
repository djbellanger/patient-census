"""Tests for ETL transforms (story 1.2)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "etl"))
import load  # noqa: E402

SPO2 = {"coding": [
    {"system": "http://loinc.org", "code": "2708-6",
     "display": "Oxygen saturation in Arterial blood"},
    {"system": "http://loinc.org", "code": "59408-5",
     "display": "Oxygen saturation in Arterial blood by Pulse oximetry"}]}


def test_reported_code_wins_over_first_code():
    assert load.observation_code(SPO2)[0] == "59408-5"


def test_first_code_kept_when_none_is_reported():
    concept = {"coding": [{"code": "2339-0", "display": "Glucose"}]}
    assert load.observation_code(concept) == ("2339-0", "Glucose")


def test_spo2_observation_loads_under_59408_5():
    obs = {"resourceType": "Observation", "id": "o1",
           "subject": {"reference": "urn:uuid:p1"}, "code": SPO2,
           "effectiveDateTime": "2026-12-01T10:00:00+00:00",
           "valueQuantity": {"value": 97.0, "unit": "%"}}
    [row] = load.t_observation(obs)
    assert row[2] == "59408-5" and row[4] == 97.0
