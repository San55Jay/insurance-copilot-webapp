DISCLAIMER_TEXT = "The score is an insurance-readiness indicator, not a binding underwriting decision."

CATEGORY_MAXES = {
    "Documentation Readiness": 25.0,
    "Property & Safety Controls": 25.0,
    "Coverage Adequacy": 20.0,
    "Claims & Loss History": 15.0,
    "Operational Risk Profile": 15.0,
}

TOTAL_POSSIBLE_SCORE = sum(CATEGORY_MAXES.values())


def calculate_assessment_result(
    business_profile: dict,
    insurance_profile: dict,
    safety_profile: dict,
    document_status: dict,
) -> dict:
    documentation_score = _documentation_score(document_status, business_profile)
    property_safety_score = _property_safety_score(safety_profile, document_status)
    coverage_score = _coverage_score(business_profile, insurance_profile)
    claims_score = _claims_score(insurance_profile, document_status)
    operations_score = _operations_score(business_profile, safety_profile, document_status)

    category_scores = {
        "Documentation Readiness": documentation_score,
        "Property & Safety Controls": property_safety_score,
        "Coverage Adequacy": coverage_score,
        "Claims & Loss History": claims_score,
        "Operational Risk Profile": operations_score,
    }

    wds_index = round(
        sum(CATEGORY_MAXES[category] - score for category, score in category_scores.items()),
        2,
    )
    readiness_score = round(TOTAL_POSSIBLE_SCORE - wds_index, 2)
    readiness_band = derive_readiness_band(readiness_score)
    category_breakdown = [
        {
            "category": category,
            "score": round(score, 2),
            "max_score": CATEGORY_MAXES[category],
            "normalized_score": round((score / CATEGORY_MAXES[category]) * 100, 2),
        }
        for category, score in category_scores.items()
    ]

    coverage_gap_flags = build_coverage_gap_flags(business_profile, insurance_profile)
    top_risk_drivers = build_top_risk_drivers(category_scores, document_status, coverage_gap_flags, safety_profile)
    recommendations = build_recommendations(
        business_profile,
        insurance_profile,
        safety_profile,
        document_status,
        category_scores,
        coverage_gap_flags,
    )
    broker_discussion_questions = build_broker_discussion_questions(coverage_gap_flags, document_status)

    return {
        "score_raw": wds_index,
        "wds_index": wds_index,
        "readiness_score": readiness_score,
        "readiness_band": readiness_band,
        "category_breakdown": category_breakdown,
        "top_risk_drivers": top_risk_drivers,
        "recommendations": recommendations,
        "coverage_gap_flags": coverage_gap_flags,
        "broker_discussion_questions": broker_discussion_questions,
        "disclaimer": DISCLAIMER_TEXT,
        "underwriting_readiness": derive_underwriting_readiness(readiness_score),
    }


def derive_readiness_band(readiness_score: float) -> str:
    if readiness_score >= 80:
        return "Strong Readiness"
    if readiness_score >= 60:
        return "Moderate Readiness"
    if readiness_score >= 40:
        return "At-Risk"
    return "High Friction"


def derive_underwriting_readiness(readiness_score: float) -> str:
    if readiness_score >= 80:
        return "Likely prepared for broker and underwriting review."
    if readiness_score >= 60:
        return "Some gaps should be fixed before renewal or broker submission."
    if readiness_score >= 40:
        return "Significant documentation, coverage, or mitigation gaps should be addressed first."
    return "High friction is likely without remediation and document preparation."


def summarize_report(assessment, business_profile: dict, result: dict) -> dict:
    executive_summary = (
        f"{assessment.company_name} received a readiness score of {assessment.readiness_score:.0f}/100 "
        f"with a Weighted Deficiency Score (WDS) Composite Index of {result['wds_index']:.0f}/100, "
        f"placing the business in {assessment.readiness_band}. "
        f"The business appears strongest where controls and documentation are already in place, "
        "and weaker where missing documents, uncovered exposures, or unresolved safety issues may slow broker submission."
    )

    broker_summary = (
        f"{assessment.company_name} is a {business_profile['business_type']} business in {business_profile['city']} "
        f"with {business_profile['years_in_operation']} years in operation and a renewal date of "
        f"{business_profile['renewal_date'] or 'not provided'}. "
        f"Current readiness indicates {result['underwriting_readiness'].lower()}"
    )

    return {
        "assessment_id": assessment.id,
        "generated_for": assessment.respondent_name,
        "company_name": assessment.company_name,
        "wds_index": result["wds_index"],
        "readiness_score": assessment.readiness_score,
        "readiness_band": assessment.readiness_band,
        "executive_summary": executive_summary,
        "underwriting_readiness": result["underwriting_readiness"],
        "top_risk_drivers": result["top_risk_drivers"],
        "recommendations": result["recommendations"],
        "coverage_gap_flags": result["coverage_gap_flags"],
        "broker_discussion_questions": result["broker_discussion_questions"],
        "broker_summary": broker_summary,
        "category_breakdown": result["category_breakdown"],
        "disclaimer": DISCLAIMER_TEXT,
    }
def build_coverage_gap_flags(business_profile: dict, insurance_profile: dict) -> list[dict]:
    flags = []

    if business_profile.get("has_inventory") and not insurance_profile.get("has_property_coverage"):
        flags.append(
            {
                "title": "Property / inventory exposure",
                "explanation": (
                    "The business appears to rely on inventory or equipment, but property coverage was not confirmed. "
                    "That may leave inventory, fixtures, or equipment exposed after covered damage."
                ),
                "ask_broker": "Ask whether property or inventory coverage is included and whether limits are still appropriate.",
            }
        )

    if business_profile.get("storefront_dependent") and not insurance_profile.get("has_business_interruption"):
        flags.append(
            {
                "title": "Revenue interruption exposure",
                "explanation": (
                    "The business appears dependent on a physical location. If a covered event forces closure, "
                    "business interruption coverage may help replace lost income."
                ),
                "ask_broker": "Ask whether business interruption coverage is included and how income loss is measured.",
            }
        )

    if business_profile.get("stores_customer_data") and not insurance_profile.get("has_cyber_coverage"):
        flags.append(
            {
                "title": "Cyber / data exposure",
                "explanation": (
                    "The business appears to store customer data, but cyber coverage was not confirmed. "
                    "A breach or ransomware event could create operational and response costs."
                ),
                "ask_broker": "Ask whether cyber coverage is needed for customer data, payment systems, or vendor access.",
            }
        )

    if business_profile.get("employee_count", 0) > 0 and not insurance_profile.get("has_workers_comp"):
        flags.append(
            {
                "title": "Employee injury / compliance exposure",
                "explanation": (
                    "The business has employees, but workers' compensation coverage was not confirmed. "
                    "That may create both injury and compliance risk."
                ),
                "ask_broker": "Ask whether workers' compensation is required and whether payroll classifications are current.",
            }
        )

    if business_profile.get("sells_alcohol") and not insurance_profile.get("has_specialty_coverage"):
        flags.append(
            {
                "title": "Liquor liability exposure",
                "explanation": (
                    "The business appears to sell alcohol, but specialty liability coverage was not confirmed. "
                    "That may need a separate review depending on operations."
                ),
                "ask_broker": "Ask whether liquor liability or another specialty form should be reviewed.",
            }
        )

    return flags


def build_top_risk_drivers(
    category_scores: dict[str, float],
    document_status: dict,
    coverage_gap_flags: list[dict],
    safety_profile: dict,
) -> list[str]:
    drivers = []
    weakest_categories = sorted(
        category_scores.items(),
        key=lambda item: item[1] / CATEGORY_MAXES[item[0]],
    )[:2]
    for category, _ in weakest_categories:
        drivers.append(f"{category} is one of the lowest-scoring readiness categories.")

    if document_status.get("loss_runs") != "uploaded":
        drivers.append("Missing loss runs may delay underwriting review.")
    if document_status.get("property_photos") != "uploaded":
        drivers.append("Property photos are not confirmed, which reduces visibility into storefront condition and controls.")
    if safety_profile.get("has_known_property_hazards"):
        drivers.append("Known property hazards were reported and may increase underwriting friction.")

    for flag in coverage_gap_flags[:2]:
        drivers.append(f"Potential gap: {flag['title']}.")

    return drivers[:5]


def build_recommendations(
    business_profile: dict,
    insurance_profile: dict,
    safety_profile: dict,
    document_status: dict,
    category_scores: dict[str, float],
    coverage_gap_flags: list[dict],
) -> list[dict]:
    recommendations = []

    if document_status.get("loss_runs") != "uploaded":
        recommendations.append(
            {
                "action": "Upload current loss runs.",
                "why_it_matters": "Loss runs help brokers and insurers understand past claims and reduce underwriting delay risk.",
                "priority": "High",
                "effort": "Medium",
                "expected_impact": "Improves documentation readiness and submission credibility.",
            }
        )

    if document_status.get("current_policy") != "uploaded":
        recommendations.append(
            {
                "action": "Add the current insurance policy or declarations page.",
                "why_it_matters": "It helps confirm what coverage already exists and what needs review before renewal.",
                "priority": "High",
                "effort": "Low",
                "expected_impact": "Improves documentation readiness and coverage review quality.",
            }
        )

    if business_profile.get("storefront_dependent") and not insurance_profile.get("has_business_interruption"):
        recommendations.append(
            {
                "action": "Confirm whether business interruption coverage is included.",
                "why_it_matters": "A physical-location business may need income protection if a covered loss forces closure.",
                "priority": "High",
                "effort": "Low",
                "expected_impact": "Improves coverage adequacy before renewal discussions.",
            }
        )

    if document_status.get("property_photos") != "uploaded":
        recommendations.append(
            {
                "action": "Add photos of the storefront, interior, fire controls, and security features.",
                "why_it_matters": "Photos help brokers and underwriters understand the condition of the property and visible mitigation steps.",
                "priority": "Medium",
                "effort": "Low",
                "expected_impact": "Improves documentation readiness and property visibility.",
            }
        )

    if safety_profile.get("has_known_property_hazards"):
        recommendations.append(
            {
                "action": "Resolve known property hazards and document the corrective work.",
                "why_it_matters": "Visible unresolved hazards can increase underwriting friction and premium pressure.",
                "priority": "High",
                "effort": "Medium",
                "expected_impact": "Improves property and safety controls.",
            }
        )

    if business_profile.get("employee_count", 0) > 0 and not insurance_profile.get("has_workers_comp"):
        recommendations.append(
            {
                "action": "Review workers' compensation coverage with your broker.",
                "why_it_matters": "Employee count suggests a workers' compensation review may be needed for injury and compliance protection.",
                "priority": "High",
                "effort": "Low",
                "expected_impact": "Reduces employee injury and compliance exposure.",
            }
        )

    if business_profile.get("stores_customer_data") and not insurance_profile.get("has_cyber_coverage"):
        recommendations.append(
            {
                "action": "Ask whether cyber coverage is appropriate for customer data or payment exposure.",
                "why_it_matters": "Customer information and online systems can create costs after a cyber event.",
                "priority": "Medium",
                "effort": "Low",
                "expected_impact": "Improves coverage adequacy for data-related exposures.",
            }
        )

    if business_profile.get("sells_alcohol") and not insurance_profile.get("has_specialty_coverage"):
        recommendations.append(
            {
                "action": "Discuss specialty liability coverage related to alcohol sales.",
                "why_it_matters": "Alcohol-related operations may require separate liability review.",
                "priority": "Medium",
                "effort": "Low",
                "expected_impact": "Improves specialty coverage readiness.",
            }
        )

    if document_status.get("business_license") != "uploaded":
        recommendations.append(
            {
                "action": "Upload a current business license.",
                "why_it_matters": "It validates active operations and helps complete the underwriting packet.",
                "priority": "Medium",
                "effort": "Low",
                "expected_impact": "Improves documentation readiness.",
            }
        )

    weakest_category = min(category_scores.items(), key=lambda item: item[1] / CATEGORY_MAXES[item[0]])[0]
    if len(recommendations) < 3:
        recommendations.append(
            {
                "action": f"Focus next on improving {weakest_category}.",
                "why_it_matters": "Addressing the lowest-scoring category is the fastest way to improve readiness before broker review.",
                "priority": "Medium",
                "effort": "Medium",
                "expected_impact": "Raises the overall readiness score in the next assessment.",
            }
        )

    return recommendations[:6]


def build_broker_discussion_questions(coverage_gap_flags: list[dict], document_status: dict) -> list[str]:
    questions = [flag["ask_broker"] for flag in coverage_gap_flags]

    if document_status.get("loss_runs") != "uploaded":
        questions.append("What is the fastest way to obtain current loss runs before renewal?")
    if document_status.get("current_policy") != "uploaded":
        questions.append("Can we review the current policy or declarations page together before renewal?")
    if document_status.get("certificates_of_insurance") != "uploaded":
        questions.append("Are certificates of insurance needed for landlords, vendors, or customers?")

    return questions[:5]


def _documentation_score(document_status: dict, business_profile: dict) -> float:
    score = 0.0
    if document_status.get("current_policy") == "uploaded":
        score += 5
    if document_status.get("loss_runs") == "uploaded":
        score += 5
    if document_status.get("lease_agreement") == "uploaded" or (
        business_profile.get("lease_or_own") == "own" and document_status.get("lease_agreement") == "not_applicable"
    ):
        score += 4
    if document_status.get("business_license") == "uploaded":
        score += 3
    if document_status.get("revenue_payroll_records") == "uploaded":
        score += 4
    if document_status.get("property_photos") == "uploaded":
        score += 4
    return score


def _property_safety_score(safety_profile: dict, document_status: dict) -> float:
    score = 0.0
    if safety_profile.get("has_fire_extinguishers") or safety_profile.get("fire_extinguishers_inspected_annually"):
        score += 5
    if safety_profile.get("has_security_cameras") or safety_profile.get("has_alarm_system"):
        score += 5
    if safety_profile.get("has_exterior_lighting"):
        score += 4
    if not safety_profile.get("has_known_property_hazards"):
        score += 5
    if safety_profile.get("has_safety_inspection") or document_status.get("safety_inspection") == "uploaded":
        score += 6
    return score


def _coverage_score(business_profile: dict, insurance_profile: dict) -> float:
    score = 0.0
    if insurance_profile.get("has_general_liability"):
        score += 5
    if insurance_profile.get("has_property_coverage"):
        score += 5
    if insurance_profile.get("has_business_interruption"):
        score += 4

    if business_profile.get("employee_count", 0) > 0:
        score += 3 if insurance_profile.get("has_workers_comp") else 0
    else:
        score += 3

    specialty_needs = 0
    specialty_hits = 0
    if business_profile.get("stores_customer_data"):
        specialty_needs += 1
        specialty_hits += 1 if insurance_profile.get("has_cyber_coverage") else 0
    if business_profile.get("sells_alcohol"):
        specialty_needs += 1
        specialty_hits += 1 if insurance_profile.get("has_specialty_coverage") else 0

    if specialty_needs == 0:
        score += 3
    else:
        score += round((specialty_hits / specialty_needs) * 3, 2)
    return score


def _claims_score(insurance_profile: dict, document_status: dict) -> float:
    prior_claims = insurance_profile.get("prior_claims")
    score = 0.0

    if prior_claims == "no":
        score += 7
        if document_status.get("loss_runs") == "uploaded" or insurance_profile.get("claims_documented"):
            score += 4
        score += 4
    elif prior_claims == "yes":
        if insurance_profile.get("claims_documented"):
            score += 4
        if insurance_profile.get("corrective_actions_completed"):
            score += 4
    else:
        score += 3
        if insurance_profile.get("claims_documented"):
            score += 4
        if insurance_profile.get("corrective_actions_completed"):
            score += 2
    return score


def _operations_score(business_profile: dict, safety_profile: dict, document_status: dict) -> float:
    score = 0.0

    years = business_profile.get("years_in_operation", 0)
    if years >= 5:
        score += 4
    elif years >= 2:
        score += 3
    elif years >= 1:
        score += 2

    if business_profile.get("employee_count", 0) >= 0 and document_status.get("revenue_payroll_records") == "uploaded":
        score += 3

    business_type = business_profile.get("business_type")
    if business_type in {"office", "service"}:
        score += 3
    elif business_type == "retail":
        score += 2.5
    elif business_type == "other":
        score += 2
    else:
        score += 1.5

    if safety_profile.get("good_maintenance_practices"):
        score += 3
    if safety_profile.get("emergency_procedures_documented"):
        score += 2
    return score
