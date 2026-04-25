from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class QuestionOptionRead(BaseModel):
    id: int
    label: str
    value: int
    order_index: int

    model_config = {"from_attributes": True}


class QuestionRead(BaseModel):
    id: int
    category: str
    prompt: str
    help_text: str | None
    weight: float
    order_index: int
    options: list[QuestionOptionRead]

    model_config = {"from_attributes": True}


class QuestionnaireRead(BaseModel):
    questions: list[QuestionRead]


class AssessmentAnswerCreate(BaseModel):
    question_id: int
    option_id: int


class AssessmentCreate(BaseModel):
    respondent_name: str = Field(min_length=2, max_length=120)
    respondent_email: EmailStr
    business_profile: "BusinessProfileCreate"
    insurance_profile: "InsuranceProfileCreate"
    safety_profile: "SafetyProfileCreate"
    document_status: "DocumentStatusCreate"


class CategoryBreakdown(BaseModel):
    category: str
    score: float
    max_score: float
    normalized_score: float


class RecommendationRead(BaseModel):
    action: str
    why_it_matters: str
    priority: Literal["High", "Medium", "Low"]
    effort: Literal["Low", "Medium", "High"]
    expected_impact: str


class CoverageGapFlagRead(BaseModel):
    title: str
    explanation: str
    ask_broker: str


class BusinessProfileCreate(BaseModel):
    business_name: str = Field(min_length=2, max_length=255)
    business_type: Literal["restaurant", "retail", "service", "office", "other"]
    address: str = Field(min_length=3, max_length=255)
    city: str = Field(min_length=2, max_length=120)
    years_in_operation: int = Field(ge=0, le=200)
    annual_revenue_range: str = Field(min_length=1, max_length=120)
    employee_count: int = Field(ge=0, le=100000)
    building_type: str = Field(min_length=2, max_length=120)
    lease_or_own: Literal["lease", "own", "unknown"]
    current_insurance_status: str = Field(min_length=2, max_length=120)
    renewal_date: date | None = None
    has_inventory: bool = False
    storefront_dependent: bool = True
    stores_customer_data: bool = False
    sells_alcohol: bool = False


class InsuranceProfileCreate(BaseModel):
    has_general_liability: bool = False
    has_property_coverage: bool = False
    has_business_interruption: bool = False
    has_workers_comp: bool = False
    has_cyber_coverage: bool = False
    has_specialty_coverage: bool = False
    prior_claims: Literal["yes", "no", "unknown"] = "unknown"
    claims_documented: bool = False
    corrective_actions_completed: bool = False


class SafetyProfileCreate(BaseModel):
    has_fire_extinguishers: bool = False
    fire_extinguishers_inspected_annually: bool = False
    has_safety_inspection: bool = False
    has_security_cameras: bool = False
    has_alarm_system: bool = False
    has_exterior_lighting: bool = False
    has_known_property_hazards: bool = False
    good_maintenance_practices: bool = False
    emergency_procedures_documented: bool = False


class DocumentStatusCreate(BaseModel):
    current_policy: Literal["uploaded", "missing", "not_applicable"] = "missing"
    loss_runs: Literal["uploaded", "missing", "not_applicable"] = "missing"
    lease_agreement: Literal["uploaded", "missing", "not_applicable"] = "missing"
    business_license: Literal["uploaded", "missing", "not_applicable"] = "missing"
    revenue_payroll_records: Literal["uploaded", "missing", "not_applicable"] = "missing"
    property_photos: Literal["uploaded", "missing", "not_applicable"] = "missing"
    safety_inspection: Literal["uploaded", "missing", "not_applicable"] = "missing"
    security_system_documentation: Literal["uploaded", "missing", "not_applicable"] = "missing"
    certificates_of_insurance: Literal["uploaded", "missing", "not_applicable"] = "missing"


class AssessmentRead(BaseModel):
    id: int
    respondent_name: str
    respondent_email: EmailStr
    company_name: str
    score_raw: float = 0
    wds_index: float
    readiness_score: float
    readiness_band: str
    created_at: datetime
    category_breakdown: list[CategoryBreakdown]
    top_risk_drivers: list[str]
    recommendations: list[RecommendationRead]
    coverage_gap_flags: list[CoverageGapFlagRead]
    disclaimer: str


class ReportRead(BaseModel):
    assessment_id: int
    generated_for: str
    company_name: str
    wds_index: float
    readiness_score: float
    readiness_band: str
    executive_summary: str
    underwriting_readiness: str
    top_risk_drivers: list[str]
    recommendations: list[RecommendationRead]
    coverage_gap_flags: list[CoverageGapFlagRead]
    broker_discussion_questions: list[str]
    broker_summary: str
    category_breakdown: list[CategoryBreakdown]
    disclaimer: str


class AssessmentDocumentRead(BaseModel):
    id: int
    document_type: str
    original_filename: str
    content_type: str | None
    notes: str | None
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class PacketRequirementRead(BaseModel):
    key: str
    label: str
    description: str
    required: bool
    status: Literal["Complete", "Partial", "Missing"]
    why_it_matters: str
    uploaded_count: int


class UnderwritingPacketRead(BaseModel):
    assessment_id: int
    wds_index: float
    readiness_band: str
    readiness_score: float
    packet_status: str
    completion_percentage: float
    missing_required_documents: list[str]
    requirements: list[PacketRequirementRead]
    uploaded_documents: list[AssessmentDocumentRead]
    broker_export_url: str
    document_readiness_label: str
