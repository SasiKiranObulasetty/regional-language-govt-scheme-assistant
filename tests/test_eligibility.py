"""Tests for deterministic rule-based eligibility checking (positive, negative, boundary)."""

from __future__ import annotations

import pytest

from backend.models import EligibilityRequest
from backend.services.eligibility import EligibilityChecker, SchemeNotFoundError


def test_farmer_positive_eligibility(eligibility_checker: EligibilityChecker) -> None:
    req = EligibilityRequest(
        age=40,
        annual_income_inr=150000,
        occupation="farmer",
        state="Andhra Pradesh",
        gender="male",
        landholding_acres=2.5,
        scheme_id="rythu-bharosa-pm-kisan",
    )
    res = eligibility_checker.evaluate(req)
    assert res.evaluated_count == 1
    assert res.eligible_count == 1
    r = res.results[0]
    assert r.eligible is True
    assert r.verdict == "eligible"
    assert r.unmet_criteria == []


def test_farmer_negative_exceeds_landholding_and_income(
    eligibility_checker: EligibilityChecker,
) -> None:
    req = EligibilityRequest(
        age=45,
        annual_income_inr=600000,
        occupation="farmer",
        state="Andhra Pradesh",
        gender="male",
        landholding_acres=8.5,
        scheme_id="rythu-bharosa-pm-kisan",
    )
    res = eligibility_checker.evaluate(req)
    assert res.eligible_count == 0
    r = res.results[0]
    assert r.eligible is False
    assert r.verdict == "not_eligible"
    unmet_names = {c.criterion for c in r.unmet_criteria}
    assert {"annual_income_inr", "landholding_acres"} <= unmet_names


def test_student_vidya_deevena_positive_and_negative(
    eligibility_checker: EligibilityChecker,
) -> None:
    eligible_req = EligibilityRequest(
        age=20,
        annual_income_inr=200000,
        occupation="student",
        state="TS",
        gender="female",
        landholding_acres=1.0,
        scheme_id="vidya-deevena-scholarship",
    )
    res_ok = eligibility_checker.evaluate(eligible_req)
    assert res_ok.eligible_count == 1
    assert res_ok.results[0].eligible is True

    ineligible_req = EligibilityRequest(
        age=20,
        annual_income_inr=450000,
        occupation="salaried_private",
        state="Telangana",
        gender="male",
        landholding_acres=1.0,
        scheme_id="vidya-deevena-scholarship",
    )
    res_fail = eligibility_checker.evaluate(ineligible_req)
    assert res_fail.eligible_count == 0
    unmet = {c.criterion for c in res_fail.results[0].unmet_criteria}
    assert {"annual_income_inr", "occupation", "student_status"} <= unmet


def test_gender_and_state_restricted_talliki_vandanam(
    eligibility_checker: EligibilityChecker,
) -> None:
    female_ap = EligibilityRequest(
        age=32,
        annual_income_inr=120000,
        occupation="homemaker",
        state="AP",
        gender="female",
        landholding_acres=0.5,
        scheme_id="amma-vodi-talliki-vandanam",
    )
    assert eligibility_checker.evaluate(female_ap).eligible_count == 1

    male_ap = EligibilityRequest(
        age=32,
        annual_income_inr=120000,
        occupation="farmer",
        state="Andhra Pradesh",
        gender="male",
        landholding_acres=0.5,
        scheme_id="amma-vodi-talliki-vandanam",
    )
    male_res = eligibility_checker.evaluate(male_ap).results[0]
    assert male_res.eligible is False
    assert [c.criterion for c in male_res.unmet_criteria] == ["gender"]

    female_ts = EligibilityRequest(
        age=32,
        annual_income_inr=120000,
        occupation="homemaker",
        state="Telangana",
        gender="female",
        landholding_acres=0.5,
        scheme_id="amma-vodi-talliki-vandanam",
    )
    ts_res = eligibility_checker.evaluate(female_ts).results[0]
    assert ts_res.eligible is False
    assert [c.criterion for c in ts_res.unmet_criteria] == ["state"]


def test_pension_age_boundaries_and_all_schemes_evaluation(
    eligibility_checker: EligibilityChecker,
) -> None:
    # Age 59 fails NTR Bharosa / Aasara (requires >= 60) and fails APY (max 40)
    age_59 = EligibilityRequest(
        age=59,
        annual_income_inr=100000,
        occupation="senior_citizen",
        state="Andhra Pradesh",
        gender="female",
        landholding_acres=0.0,
    )
    res_59 = eligibility_checker.evaluate(age_59)
    assert res_59.evaluated_count == 10
    by_id = {r.scheme_id: r for r in res_59.results}
    assert by_id["ntr-bharosa-aasara-pension"].eligible is False
    assert by_id["aarogyasri-health-assurance"].eligible is True

    # Age 60 passes NTR Bharosa / Aasara
    age_60 = EligibilityRequest(
        age=60,
        annual_income_inr=100000,
        occupation="senior_citizen",
        state="Andhra Pradesh",
        gender="female",
        landholding_acres=0.0,
        scheme_id="ntr-bharosa-aasara-pension",
    )
    assert eligibility_checker.evaluate(age_60).eligible_count == 1


def test_unknown_scheme_id_raises_error(eligibility_checker: EligibilityChecker) -> None:
    req = EligibilityRequest(
        age=30,
        annual_income_inr=100000,
        occupation="farmer",
        state="Andhra Pradesh",
        gender="male",
        landholding_acres=1.0,
        scheme_id="non-existent-scheme",
    )
    with pytest.raises(SchemeNotFoundError):
        eligibility_checker.evaluate(req)
