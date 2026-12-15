"""Deterministic rule-based eligibility checker across verified welfare schemes."""

from __future__ import annotations

from backend.models import (
    EligibilityRequest,
    EligibilityResponse,
    RuleCriterionResult,
    SchemeEligibilityResult,
)
from backend.services.corpus_loader import CorpusData, SchemeRecord

STATE_ALIASES: dict[str, str] = {
    "ap": "Andhra Pradesh",
    "andhra pradesh": "Andhra Pradesh",
    "ts": "Telangana",
    "tg": "Telangana",
    "telangana": "Telangana",
    "all india": "All India",
    "india": "All India",
}


class SchemeNotFoundError(KeyError):
    """Raised when a requested scheme_id does not exist in the corpus."""


def normalize_state_name(state: str) -> str:
    cleaned = " ".join(state.strip().split())
    return STATE_ALIASES.get(cleaned.lower(), cleaned)


class EligibilityChecker:
    """Evaluates citizen attributes deterministically against scheme policy rules."""

    def __init__(self, corpus: CorpusData) -> None:
        self.corpus = corpus

    def evaluate(self, req: EligibilityRequest) -> EligibilityResponse:
        if req.scheme_id:
            if req.scheme_id not in self.corpus.schemes_by_id:
                raise SchemeNotFoundError(f"Unknown scheme_id: {req.scheme_id}")
            targets = [self.corpus.schemes_by_id[req.scheme_id]]
        else:
            targets = list(self.corpus.schemes)

        results = [self._evaluate_scheme(req, scheme) for scheme in targets]
        # Sort eligible schemes first, then by fewer unmet criteria
        results.sort(key=lambda r: (not r.eligible, len(r.unmet_criteria), r.scheme_name_en))
        eligible_count = sum(1 for r in results if r.eligible)

        return EligibilityResponse(
            evaluated_count=len(results),
            eligible_count=eligible_count,
            results=results,
        )

    def _evaluate_scheme(
        self, req: EligibilityRequest, scheme: SchemeRecord
    ) -> SchemeEligibilityResult:
        rules = scheme.eligibility_rules
        matched: list[RuleCriterionResult] = []
        unmet: list[RuleCriterionResult] = []

        def record(res: RuleCriterionResult) -> None:
            if res.passed:
                matched.append(res)
            else:
                unmet.append(res)

        # 1. Age
        min_age = int(rules.get("min_age", 0))
        max_age = int(rules.get("max_age", 120))
        age_ok = min_age <= req.age <= max_age
        record(
            RuleCriterionResult(
                criterion="age",
                passed=age_ok,
                expected=f"{min_age}-{max_age} years",
                actual=f"{req.age} years",
                message_en=(
                    f"Age {req.age} is within {min_age}-{max_age} years."
                    if age_ok
                    else f"Age {req.age} is outside required range ({min_age}-{max_age} years)."
                ),
                message_te=(
                    f"వయస్సు {req.age} సంవత్సరాలు అర్హత పరిమితి ({min_age}-{max_age}) లోపు ఉంది."
                    if age_ok
                    else f"వయస్సు {req.age} సంవత్సరాలు కావలసిన పరిమితి ({min_age}-{max_age}) లోపు లేదు."
                ),
            )
        )

        # 2. Annual Income
        max_income = rules.get("max_annual_income_inr")
        if max_income is not None:
            max_income_int = int(max_income)
            income_ok = req.annual_income_inr <= max_income_int
            record(
                RuleCriterionResult(
                    criterion="annual_income_inr",
                    passed=income_ok,
                    expected=f"<= Rs. {max_income_int:,}",
                    actual=f"Rs. {req.annual_income_inr:,}",
                    message_en=(
                        f"Annual income Rs. {req.annual_income_inr:,} meets <= Rs. {max_income_int:,} limit."
                        if income_ok
                        else f"Annual income Rs. {req.annual_income_inr:,} exceeds Rs. {max_income_int:,} cap."
                    ),
                    message_te=(
                        f"వార్షిక ఆదాయం రూ. {req.annual_income_inr:,} పరిమితి (రూ. {max_income_int:,}) లోపు ఉంది."
                        if income_ok
                        else f"వార్షిక ఆదాయం రూ. {req.annual_income_inr:,} గరిష్ట పరిమితి రూ. {max_income_int:,} కంటే ఎక్కువ."
                    ),
                )
            )

        # 3. Occupation
        allowed_occ = [str(o).lower() for o in rules.get("allowed_occupations", ["any"])]
        occ_ok = "any" in allowed_occ or req.occupation.lower() in allowed_occ
        record(
            RuleCriterionResult(
                criterion="occupation",
                passed=occ_ok,
                expected=", ".join(allowed_occ),
                actual=req.occupation,
                message_en=(
                    f"Occupation '{req.occupation}' is eligible."
                    if occ_ok
                    else f"Occupation '{req.occupation}' is not among eligible roles ({', '.join(allowed_occ)})."
                ),
                message_te=(
                    f"వృత్తి '{req.occupation}' ఈ పథకానికి అర్హమైనది."
                    if occ_ok
                    else f"వృత్తి '{req.occupation}' ఈ పథకం అర్హత వర్గాలలో ({', '.join(allowed_occ)}) లేదు."
                ),
            )
        )

        # 4. State / Jurisdiction
        allowed_states = [str(s) for s in rules.get("allowed_states", ["All India"])]
        norm_state = normalize_state_name(req.state)
        state_ok = (
            "All India" in allowed_states
            or norm_state.lower() in {s.lower() for s in allowed_states}
        )
        record(
            RuleCriterionResult(
                criterion="state",
                passed=state_ok,
                expected=", ".join(allowed_states),
                actual=norm_state,
                message_en=(
                    f"State '{norm_state}' is covered ({', '.join(allowed_states)})."
                    if state_ok
                    else f"State '{norm_state}' is outside covered states ({', '.join(allowed_states)})."
                ),
                message_te=(
                    f"రాష్ట్రం '{norm_state}' ఈ పథకం పరిధిలోకి వస్తుంది."
                    if state_ok
                    else f"రాష్ట్రం '{norm_state}' ఈ పథకం వర్తించే రాష్ట్రాలలో ({', '.join(allowed_states)}) లేదు."
                ),
            )
        )

        # 5. Gender
        allowed_genders = [str(g).lower() for g in rules.get("allowed_genders", ["any"])]
        gender_ok = "any" in allowed_genders or req.gender.lower() in allowed_genders
        record(
            RuleCriterionResult(
                criterion="gender",
                passed=gender_ok,
                expected=", ".join(allowed_genders),
                actual=req.gender,
                message_en=(
                    f"Gender '{req.gender}' meets scheme criteria."
                    if gender_ok
                    else f"Scheme is restricted to {', '.join(allowed_genders)} beneficiaries."
                ),
                message_te=(
                    f"లింగ నిర్ధారణ '{req.gender}' అర్హతకు అనుగుణంగా ఉంది."
                    if gender_ok
                    else f"ఈ పథకం కేవలం {', '.join(allowed_genders)} లబ్ధిదారులకు మాత్రమే వర్తిస్తుంది."
                ),
            )
        )

        # 6. Landholding
        min_land = rules.get("min_landholding_acres")
        max_land = rules.get("max_landholding_acres")
        if min_land is not None or max_land is not None:
            min_val = float(min_land) if min_land is not None else 0.0
            max_val = float(max_land) if max_land is not None else float("inf")
            land_ok = min_val <= req.landholding_acres <= max_val
            expected_str = (
                f"{min_val}-{max_val} acres"
                if max_land is not None and min_land is not None
                else (f">= {min_val} acres" if min_land is not None else f"<= {max_val} acres")
            )
            record(
                RuleCriterionResult(
                    criterion="landholding_acres",
                    passed=land_ok,
                    expected=expected_str,
                    actual=f"{req.landholding_acres} acres",
                    message_en=(
                        f"Landholding {req.landholding_acres} acres meets {expected_str}."
                        if land_ok
                        else f"Landholding {req.landholding_acres} acres fails required {expected_str}."
                    ),
                    message_te=(
                        f"భూమి విస్తీర్ణం {req.landholding_acres} ఎకరాలు నిబంధన ({expected_str}) ప్రకారం సరిపోతుంది."
                        if land_ok
                        else f"భూమి విస్తీర్ణం {req.landholding_acres} ఎకరాలు కావలసిన {expected_str} పరిమితికి సరిపోదు."
                    ),
                )
            )

        # 7. Student enrollment check (if required)
        if rules.get("requires_student"):
            student_flag = (
                req.is_student if req.is_student is not None else (req.occupation == "student")
            )
            student_ok = bool(student_flag)
            record(
                RuleCriterionResult(
                    criterion="student_status",
                    passed=student_ok,
                    expected="Enrolled student (true)",
                    actual=str(student_flag).lower(),
                    message_en=(
                        "Confirmed active student enrollment."
                        if student_ok
                        else "Scheme requires active enrollment as a student."
                    ),
                    message_te=(
                        "విద్యార్థి నమోదు ధృవీకరించబడింది."
                        if student_ok
                        else "ఈ పథకానికి ప్రస్తుతం చదువుతున్న విద్యార్థి అయి ఉండాలి."
                    ),
                )
            )

        is_eligible = len(unmet) == 0
        return SchemeEligibilityResult(
            scheme_id=scheme.scheme_id,
            scheme_name_en=scheme.name_en,
            scheme_name_te=scheme.name_te,
            category=scheme.category,
            jurisdiction=scheme.jurisdiction,
            verdict="eligible" if is_eligible else "not_eligible",
            eligible=is_eligible,
            matched_criteria=matched,
            unmet_criteria=unmet,
            benefits_en=scheme.benefits_en,
            benefits_te=scheme.benefits_te,
            rule_section_ref=str(rules.get("rule_section_ref", "Eligibility Guidelines")),
            official_portal=scheme.official_portal,
        )
