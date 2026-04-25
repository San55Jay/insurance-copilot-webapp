import json
from contextlib import asynccontextmanager
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import get_settings
from app.database import Base, engine, get_db
from app.models import Assessment, AssessmentDocument, AssessmentSnapshot
from app.schemas import (
    AssessmentCreate,
    AssessmentDocumentRead,
    AssessmentRead,
    PacketRequirementRead,
    ReportRead,
    UnderwritingPacketRead,
)
from app.scoring import calculate_assessment_result, summarize_report

settings = get_settings()
UPLOAD_ROOT = Path(__file__).resolve().parent.parent / "uploads"

DOCUMENT_REQUIREMENTS = [
    {
        "key": "current_policy",
        "label": "Current insurance policy",
        "description": "Declarations page or policy summary.",
        "why_it_matters": "Confirms what coverage already exists before renewal.",
    },
    {
        "key": "loss_runs",
        "label": "Loss runs",
        "description": "Claims history from the current or prior insurer.",
        "why_it_matters": "Shows whether the business has prior claims and whether the record is clear.",
    },
    {
        "key": "lease_agreement",
        "label": "Lease agreement",
        "description": "Lease or occupancy agreement for the location.",
        "why_it_matters": "Clarifies property obligations, landlord requirements, and occupancy details.",
    },
    {
        "key": "business_license",
        "label": "Business license",
        "description": "Current license or registration.",
        "why_it_matters": "Validates that the business is operating legally.",
    },
    {
        "key": "revenue_payroll_records",
        "label": "Revenue / payroll records",
        "description": "Recent payroll or revenue support documents.",
        "why_it_matters": "Supports underwriting, rating, and employee exposure review.",
    },
    {
        "key": "property_photos",
        "label": "Property photos",
        "description": "Exterior, interior, storefront, and visible controls.",
        "why_it_matters": "Helps demonstrate condition, occupancy, and mitigation controls.",
    },
    {
        "key": "safety_inspection",
        "label": "Fire / safety inspection records",
        "description": "Inspection records or safety check documentation.",
        "why_it_matters": "Supports the safety posture and documented controls.",
    },
    {
        "key": "security_system_documentation",
        "label": "Security system documentation",
        "description": "Alarm, camera, or security lighting details.",
        "why_it_matters": "Shows that security controls are in place and documented.",
    },
    {
        "key": "certificates_of_insurance",
        "label": "Certificates of insurance",
        "description": "Current COIs for landlord, vendors, or customers when relevant.",
        "why_it_matters": "Shows existing coverage relationships and contractual requirements.",
    },
]


@asynccontextmanager
async def lifespan(_: FastAPI):
    UPLOAD_ROOT.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check() -> dict[str, str]:
    return {"status": "ok"}


def get_assessment_or_404(db: Session, assessment_id: int) -> Assessment:
    assessment = db.scalar(
        select(Assessment)
        .where(Assessment.id == assessment_id)
        .options(selectinload(Assessment.documents), selectinload(Assessment.snapshot))
    )
    if assessment is None:
        raise HTTPException(status_code=404, detail="Assessment not found.")
    if assessment.snapshot is None:
        raise HTTPException(status_code=404, detail="Assessment snapshot not found.")
    return assessment


def decode_snapshot(snapshot: AssessmentSnapshot) -> tuple[dict, dict, dict, dict]:
    return (
        json.loads(snapshot.business_profile_json),
        json.loads(snapshot.insurance_profile_json),
        json.loads(snapshot.safety_profile_json),
        json.loads(snapshot.document_status_json),
    )


def requirement_is_required(key: str, business_profile: dict) -> bool:
    if key == "lease_agreement":
        return business_profile.get("lease_or_own") != "own"
    if key == "security_system_documentation":
        return business_profile.get("business_type") in {"restaurant", "retail"}
    if key == "certificates_of_insurance":
        return business_profile.get("lease_or_own") == "lease"
    return True


def build_packet_payload(assessment: Assessment, business_profile: dict, document_status: dict) -> UnderwritingPacketRead:
    uploaded_counts: dict[str, int] = {}
    for document in assessment.documents:
        uploaded_counts[document.document_type] = uploaded_counts.get(document.document_type, 0) + 1

    requirements: list[PacketRequirementRead] = []
    completion_total = 0.0
    completion_possible = 0.0
    missing_required_documents: list[str] = []

    for item in DOCUMENT_REQUIREMENTS:
        key = item["key"]
        user_status = document_status.get(key, "missing")
        uploaded_count = uploaded_counts.get(key, 0)
        required = requirement_is_required(key, business_profile)

        if uploaded_count > 0 or user_status == "not_applicable":
            status = "Complete"
            completion_value = 1.0
        elif user_status == "uploaded":
            status = "Partial"
            completion_value = 0.5
        else:
            status = "Missing"
            completion_value = 0.0

        if required:
            completion_possible += 1.0
            completion_total += completion_value
            if status == "Missing":
                missing_required_documents.append(item["label"])

        requirements.append(
            PacketRequirementRead(
                key=key,
                label=item["label"],
                description=item["description"],
                required=required,
                status=status,
                why_it_matters=item["why_it_matters"],
                uploaded_count=uploaded_count,
            )
        )

    completion_percentage = round((completion_total / completion_possible) * 100, 2) if completion_possible else 100.0

    if completion_percentage >= 80:
        packet_status = "Ready for broker review"
        document_readiness_label = "Complete"
    elif completion_percentage >= 50:
        packet_status = "Partial packet"
        document_readiness_label = "Partial"
    else:
        packet_status = "Missing core underwriting materials"
        document_readiness_label = "Missing"

    return UnderwritingPacketRead(
        assessment_id=assessment.id,
        wds_index=assessment.score_raw,
        readiness_band=assessment.readiness_band,
        readiness_score=assessment.readiness_score,
        packet_status=packet_status,
        completion_percentage=completion_percentage,
        missing_required_documents=missing_required_documents,
        requirements=requirements,
        uploaded_documents=[AssessmentDocumentRead.model_validate(document) for document in assessment.documents],
        broker_export_url=f"{settings.api_prefix}/assessments/{assessment.id}/broker-export.pdf",
        document_readiness_label=document_readiness_label,
    )


def render_broker_export(
    assessment: Assessment,
    business_profile: dict,
    report: ReportRead,
    packet: UnderwritingPacketRead,
) -> str:
    category_rows = "".join(
        (
            f"<tr><td>{item.category}</td><td>{item.score:.0f}/{item.max_score:.0f}</td>"
            f"<td>{item.normalized_score:.0f}%</td></tr>"
        )
        for item in report.category_breakdown
    )
    recommendation_rows = "".join(
        (
            "<tr>"
            f"<td>{item.priority}</td>"
            f"<td>{item.action}</td>"
            f"<td>{item.why_it_matters}</td>"
            f"<td>{item.effort}</td>"
            f"<td>{item.expected_impact}</td>"
            "</tr>"
        )
        for item in report.recommendations
    )
    gap_items = "".join(
        f"<li><strong>{item.title}</strong>: {item.explanation}<br/><em>{item.ask_broker}</em></li>"
        for item in report.coverage_gap_flags
    ) or "<li>No major potential gaps were flagged in this intake.</li>"
    missing_items = "".join(f"<li>{item}</li>" for item in packet.missing_required_documents) or "<li>None</li>"
    question_items = "".join(f"<li>{item}</li>" for item in report.broker_discussion_questions)
    risk_items = "".join(f"<li>{item}</li>" for item in report.top_risk_drivers)

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>CoverReady SMB - Broker Summary</title>
    <style>
      :root {{
        color-scheme: light;
        --ink: #142132;
        --muted: #5d6b80;
        --line: #d8e0ea;
        --panel: #ffffff;
        --wash: #f2f7f7;
        --accent: #0f766e;
      }}
      * {{ box-sizing: border-box; }}
      body {{ margin: 0; font-family: Arial, sans-serif; color: var(--ink); background: var(--wash); }}
      .page {{ width: min(980px, calc(100vw - 32px)); margin: 20px auto 40px; }}
      .panel {{ background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 22px; margin-bottom: 14px; }}
      .hero {{ background: linear-gradient(135deg, #0f766e, #155e75); color: white; }}
      .eyebrow {{ text-transform: uppercase; letter-spacing: 0.12em; font-size: 12px; opacity: 0.8; margin: 0 0 6px; }}
      .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }}
      .stats {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }}
      .stat {{ background: rgba(255,255,255,0.12); border-radius: 14px; padding: 12px; }}
      .stat span {{ display: block; font-size: 12px; opacity: 0.8; margin-bottom: 6px; }}
      table {{ width: 100%; border-collapse: collapse; }}
      th, td {{ text-align: left; border-bottom: 1px solid var(--line); padding: 10px 8px; vertical-align: top; }}
      th {{ color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; }}
      ul {{ margin: 0; padding-left: 18px; }}
      li + li {{ margin-top: 8px; }}
      .disclaimer {{ color: var(--muted); font-size: 13px; }}
      @media print {{
        body {{ background: white; }}
        .page {{ width: 100%; margin: 0; }}
        .panel {{ break-inside: avoid; }}
      }}
      @media (max-width: 760px) {{
        .grid, .stats {{ grid-template-columns: 1fr; }}
      }}
    </style>
  </head>
  <body>
    <main class="page">
      <section class="panel hero">
        <p class="eyebrow">CoverReady SMB</p>
        <h1>{assessment.company_name}</h1>
        <p>Insurance readiness summary for {business_profile['business_type']} business in {business_profile['city']}</p>
        <div class="stats">
          <div class="stat"><span>Readiness score</span><strong>{assessment.readiness_score:.0f}/100</strong></div>
          <div class="stat"><span>WDS Composite Index</span><strong>{assessment.score_raw:.0f}/100</strong></div>
          <div class="stat"><span>Status</span><strong>{assessment.readiness_band}</strong></div>
          <div class="stat"><span>Packet status</span><strong>{packet.packet_status}</strong></div>
        </div>
      </section>
      <section class="panel">
        <p class="eyebrow">Business Profile</p>
        <div class="grid">
          <div>
            <p><strong>Business:</strong> {assessment.company_name}</p>
            <p><strong>Type:</strong> {business_profile['business_type']}</p>
            <p><strong>Location:</strong> {business_profile['city']}</p>
            <p><strong>Years in operation:</strong> {business_profile['years_in_operation']}</p>
          </div>
          <div>
            <p><strong>Employees:</strong> {business_profile['employee_count']}</p>
            <p><strong>Revenue range:</strong> {business_profile['annual_revenue_range']}</p>
            <p><strong>Lease or own:</strong> {business_profile['lease_or_own']}</p>
            <p><strong>Insurance status:</strong> {business_profile['current_insurance_status']}</p>
          </div>
        </div>
      </section>
      <section class="panel">
        <p class="eyebrow">Readiness Score</p>
        <p>{report.executive_summary}</p>
        <p class="disclaimer">{report.disclaimer}</p>
        <table>
          <thead>
            <tr><th>Category</th><th>Score</th><th>Readiness</th></tr>
          </thead>
          <tbody>{category_rows}</tbody>
        </table>
      </section>
      <section class="panel grid">
        <div>
          <p class="eyebrow">Top Risk Drivers</p>
          <ul>{risk_items}</ul>
        </div>
        <div>
          <p class="eyebrow">Broker Discussion Questions</p>
          <ul>{question_items}</ul>
        </div>
      </section>
      <section class="panel">
        <p class="eyebrow">Recommended Actions Before Broker Submission</p>
        <table>
          <thead>
            <tr><th>Priority</th><th>Action</th><th>Why it matters</th><th>Effort</th><th>Impact</th></tr>
          </thead>
          <tbody>{recommendation_rows}</tbody>
        </table>
      </section>
      <section class="panel grid">
        <div>
          <p class="eyebrow">Potential Coverage Gaps to Discuss</p>
          <ul>{gap_items}</ul>
        </div>
        <div>
          <p class="eyebrow">Missing Documents</p>
          <ul>{missing_items}</ul>
        </div>
      </section>
    </main>
  </body>
</html>"""


def build_broker_export_pdf(
    assessment: Assessment,
    business_profile: dict,
    report: ReportRead,
    packet: UnderwritingPacketRead,
) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=LETTER,
        rightMargin=0.65 * inch,
        leftMargin=0.65 * inch,
        topMargin=0.6 * inch,
        bottomMargin=0.6 * inch,
        title=f"CoverReady SMB - {assessment.company_name}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleAccent", parent=styles["Title"], textColor=colors.HexColor("#142132"), fontSize=22)
    section_style = ParagraphStyle("SectionHeader", parent=styles["Heading2"], textColor=colors.HexColor("#0f766e"), fontSize=13)
    body_style = ParagraphStyle("BodyCopy", parent=styles["BodyText"], fontSize=9.5, leading=13)

    story = [
        Paragraph("CoverReady SMB", styles["Heading5"]),
        Paragraph(assessment.company_name, title_style),
        Paragraph(
            f"{business_profile['business_type']} business in {business_profile['city']} | Renewal date: "
            f"{business_profile.get('renewal_date') or 'Not provided'}",
            body_style,
        ),
        Spacer(1, 0.18 * inch),
    ]

    summary_table = Table(
        [
            ["Readiness", "WDS Index", "Status", "Packet", "Disclaimer"],
            [
                f"{assessment.readiness_score:.0f}/100",
                f"{assessment.score_raw:.0f}/100",
                assessment.readiness_band,
                packet.packet_status,
                report.disclaimer,
            ],
        ],
        colWidths=[0.95 * inch, 0.95 * inch, 1.35 * inch, 1.45 * inch, 2.8 * inch],
    )
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#f4fbfa")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d7dfeb")),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.extend([summary_table, Spacer(1, 0.18 * inch)])

    story.extend(
        [
            Paragraph("Category Breakdown", section_style),
            Table(
                [["Category", "Score", "Readiness"]]
                + [
                    [item.category, f"{item.score:.0f}/{item.max_score:.0f}", f"{item.normalized_score:.0f}%"]
                    for item in report.category_breakdown
                ],
                colWidths=[2.8 * inch, 1.2 * inch, 1.2 * inch],
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e6f4f1")),
                        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#d7dfeb")),
                        ("PADDING", (0, 0), (-1, -1), 6),
                    ]
                ),
            ),
            Spacer(1, 0.14 * inch),
            Paragraph("Top Risk Drivers", section_style),
            Paragraph("<br/>".join(f"- {item}" for item in report.top_risk_drivers), body_style),
            Spacer(1, 0.14 * inch),
            Paragraph("Recommended Actions", section_style),
            Paragraph(
                "<br/>".join(
                    f"{item.priority}: {item.action} ({item.effort} effort, {item.expected_impact})"
                    for item in report.recommendations
                ),
                body_style,
            ),
            Spacer(1, 0.14 * inch),
            Paragraph("Potential Coverage Gaps", section_style),
            Paragraph(
                "<br/>".join(
                    f"{item.title}: {item.explanation} Ask broker: {item.ask_broker}"
                    for item in report.coverage_gap_flags
                )
                or "No major potential gaps were flagged in this intake.",
                body_style,
            ),
            Spacer(1, 0.14 * inch),
            Paragraph("Missing Documents", section_style),
            Paragraph("<br/>".join(packet.missing_required_documents) or "None", body_style),
            Spacer(1, 0.14 * inch),
            Paragraph("Broker Discussion Questions", section_style),
            Paragraph("<br/>".join(report.broker_discussion_questions), body_style),
        ]
    )

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()


@app.post(f"{settings.api_prefix}/assessments", response_model=AssessmentRead, status_code=201)
def create_assessment(payload: AssessmentCreate, db: Session = Depends(get_db)) -> AssessmentRead:
    business_profile = payload.business_profile.model_dump(mode="json")
    insurance_profile = payload.insurance_profile.model_dump(mode="json")
    safety_profile = payload.safety_profile.model_dump(mode="json")
    document_status = payload.document_status.model_dump(mode="json")

    result = calculate_assessment_result(business_profile, insurance_profile, safety_profile, document_status)

    assessment = Assessment(
        respondent_name=payload.respondent_name,
        respondent_email=payload.respondent_email,
        company_name=business_profile["business_name"],
        score_raw=result["score_raw"],
        readiness_score=result["readiness_score"],
        readiness_band=result["readiness_band"],
    )
    assessment.snapshot = AssessmentSnapshot(
        business_profile_json=json.dumps(business_profile),
        insurance_profile_json=json.dumps(insurance_profile),
        safety_profile_json=json.dumps(safety_profile),
        document_status_json=json.dumps(document_status),
    )

    db.add(assessment)
    db.commit()
    db.refresh(assessment)

    return AssessmentRead(
        id=assessment.id,
        respondent_name=assessment.respondent_name,
        respondent_email=assessment.respondent_email,
        company_name=assessment.company_name,
        score_raw=assessment.score_raw,
        wds_index=result["wds_index"],
        readiness_score=assessment.readiness_score,
        readiness_band=assessment.readiness_band,
        created_at=assessment.created_at,
        category_breakdown=result["category_breakdown"],
        top_risk_drivers=result["top_risk_drivers"],
        recommendations=result["recommendations"],
        coverage_gap_flags=result["coverage_gap_flags"],
        disclaimer=result["disclaimer"],
    )


@app.get(f"{settings.api_prefix}/assessments/{{assessment_id}}", response_model=AssessmentRead)
def get_assessment(assessment_id: int, db: Session = Depends(get_db)) -> AssessmentRead:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, insurance_profile, safety_profile, document_status = decode_snapshot(assessment.snapshot)
    result = calculate_assessment_result(business_profile, insurance_profile, safety_profile, document_status)

    return AssessmentRead(
        id=assessment.id,
        respondent_name=assessment.respondent_name,
        respondent_email=assessment.respondent_email,
        company_name=assessment.company_name,
        score_raw=assessment.score_raw,
        wds_index=result["wds_index"],
        readiness_score=assessment.readiness_score,
        readiness_band=assessment.readiness_band,
        created_at=assessment.created_at,
        category_breakdown=result["category_breakdown"],
        top_risk_drivers=result["top_risk_drivers"],
        recommendations=result["recommendations"],
        coverage_gap_flags=result["coverage_gap_flags"],
        disclaimer=result["disclaimer"],
    )


@app.get(f"{settings.api_prefix}/assessments/{{assessment_id}}/report", response_model=ReportRead)
def get_assessment_report(assessment_id: int, db: Session = Depends(get_db)) -> ReportRead:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, insurance_profile, safety_profile, document_status = decode_snapshot(assessment.snapshot)
    result = calculate_assessment_result(business_profile, insurance_profile, safety_profile, document_status)
    return ReportRead(**summarize_report(assessment, business_profile, result))


@app.get(f"{settings.api_prefix}/assessments/{{assessment_id}}/packet", response_model=UnderwritingPacketRead)
def get_underwriting_packet(assessment_id: int, db: Session = Depends(get_db)) -> UnderwritingPacketRead:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, _, _, document_status = decode_snapshot(assessment.snapshot)
    return build_packet_payload(assessment, business_profile, document_status)


@app.post(
    f"{settings.api_prefix}/assessments/{{assessment_id}}/documents",
    response_model=UnderwritingPacketRead,
    status_code=201,
)
async def upload_assessment_document(
    assessment_id: int,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    notes: str | None = Form(default=None),
    db: Session = Depends(get_db),
) -> UnderwritingPacketRead:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, _, _, document_status = decode_snapshot(assessment.snapshot)

    valid_types = {item["key"] for item in DOCUMENT_REQUIREMENTS}
    if document_type not in valid_types:
        raise HTTPException(status_code=400, detail="Invalid document type.")

    safe_name = f"{uuid4().hex}_{file.filename or 'upload'}"
    assessment_upload_dir = UPLOAD_ROOT / str(assessment.id)
    assessment_upload_dir.mkdir(parents=True, exist_ok=True)
    target_path = assessment_upload_dir / safe_name
    target_path.write_bytes(await file.read())

    db.add(
        AssessmentDocument(
            assessment_id=assessment.id,
            document_type=document_type,
            original_filename=file.filename or safe_name,
            storage_path=str(target_path),
            content_type=file.content_type,
            notes=notes,
        )
    )
    db.commit()

    refreshed = get_assessment_or_404(db, assessment_id)
    return build_packet_payload(refreshed, business_profile, document_status)


@app.get(f"{settings.api_prefix}/assessments/{{assessment_id}}/broker-export", response_class=HTMLResponse)
def broker_export(assessment_id: int, db: Session = Depends(get_db)) -> HTMLResponse:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, insurance_profile, safety_profile, document_status = decode_snapshot(assessment.snapshot)
    result = calculate_assessment_result(business_profile, insurance_profile, safety_profile, document_status)
    report = ReportRead(**summarize_report(assessment, business_profile, result))
    packet = build_packet_payload(assessment, business_profile, document_status)
    return HTMLResponse(content=render_broker_export(assessment, business_profile, report, packet))


@app.get(f"{settings.api_prefix}/assessments/{{assessment_id}}/broker-export.pdf")
def broker_export_pdf(assessment_id: int, db: Session = Depends(get_db)) -> StreamingResponse:
    assessment = get_assessment_or_404(db, assessment_id)
    business_profile, insurance_profile, safety_profile, document_status = decode_snapshot(assessment.snapshot)
    result = calculate_assessment_result(business_profile, insurance_profile, safety_profile, document_status)
    report = ReportRead(**summarize_report(assessment, business_profile, result))
    packet = build_packet_payload(assessment, business_profile, document_status)
    pdf_bytes = build_broker_export_pdf(assessment, business_profile, report, packet)
    filename = f"{assessment.company_name.lower().replace(' ', '-')}-broker-summary.pdf"
    return StreamingResponse(
        BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
