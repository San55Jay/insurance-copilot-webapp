import { useState } from "react";
import {
  fetchPacket,
  fetchReport,
  getBrokerExportPreviewUrl,
  getBrokerExportUrl,
  submitAssessment,
  uploadDocument,
} from "./api";

const initialForm = {
  respondent_name: "",
  respondent_email: "",
  business_profile: {
    business_name: "",
    business_type: "service",
    address: "",
    city: "",
    years_in_operation: 1,
    annual_revenue_range: "Under $250k",
    employee_count: 0,
    building_type: "Hybrid online + in-person practice",
    lease_or_own: "lease",
    current_insurance_status: "Currently insured",
    renewal_date: "",
    has_inventory: false,
    storefront_dependent: false,
    stores_customer_data: true,
    sells_alcohol: false,
  },
  insurance_profile: {
    has_general_liability: true,
    has_property_coverage: false,
    has_business_interruption: false,
    has_workers_comp: false,
    has_cyber_coverage: false,
    has_specialty_coverage: false,
    prior_claims: "unknown",
    claims_documented: false,
    corrective_actions_completed: false,
  },
  safety_profile: {
    has_fire_extinguishers: true,
    fire_extinguishers_inspected_annually: false,
    has_safety_inspection: false,
    has_security_cameras: false,
    has_alarm_system: false,
    has_exterior_lighting: false,
    has_known_property_hazards: false,
    good_maintenance_practices: true,
    emergency_procedures_documented: false,
  },
  document_status: {
    current_policy: "missing",
    loss_runs: "missing",
    lease_agreement: "missing",
    business_license: "missing",
    revenue_payroll_records: "missing",
    property_photos: "missing",
    safety_inspection: "missing",
    security_system_documentation: "missing",
    certificates_of_insurance: "missing",
  },
};

const initialUploadForm = {
  documentType: "current_policy",
  notes: "",
  file: null,
};

function bandTone(band) {
  if (band === "Strong Readiness") return "strong";
  if (band === "Moderate Readiness") return "moderate";
  if (band === "At-Risk") return "atrisk";
  return "friction";
}

function Field({ label, children, required = false, hint }) {
  return (
    <label className="field">
      <span>
        {label}
        {required ? <em>Required</em> : null}
      </span>
      {children}
      {hint ? <small>{hint}</small> : null}
    </label>
  );
}

function Checkbox({ label, checked, onChange, hint }) {
  return (
    <label className="checkbox-card">
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
      <div>
        <strong>{label}</strong>
        {hint ? <small>{hint}</small> : null}
      </div>
    </label>
  );
}

export default function App() {
  const [form, setForm] = useState(initialForm);
  const [result, setResult] = useState(null);
  const [report, setReport] = useState(null);
  const [packet, setPacket] = useState(null);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [uploadForm, setUploadForm] = useState(initialUploadForm);
  const [uploading, setUploading] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);

  function updateRoot(key, value) {
    setForm((current) => ({ ...current, [key]: value }));
  }

  function updateSection(section, key, value) {
    setForm((current) => ({
      ...current,
      [section]: {
        ...current[section],
        [key]: value,
      },
    }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    const requiredValues = [
      form.respondent_name,
      form.respondent_email,
      form.business_profile.business_name,
      form.business_profile.address,
      form.business_profile.city,
    ];
    if (requiredValues.some((value) => !String(value).trim())) {
      setError("Complete the required business profile fields before generating the readiness score.");
      return;
    }

    try {
      setSubmitting(true);
      const assessmentPayload = {
        ...form,
        business_profile: {
          ...form.business_profile,
          renewal_date: form.business_profile.renewal_date || null,
        },
      };
      const assessment = await submitAssessment(assessmentPayload);
      setResult(assessment);
      const [reportData, packetData] = await Promise.all([
        fetchReport(assessment.id),
        fetchPacket(assessment.id),
      ]);
      setReport(reportData);
      setPacket(packetData);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  function editResponses() {
    setResult(null);
    setReport(null);
    setPacket(null);
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function startOver() {
    setForm(initialForm);
    setResult(null);
    setReport(null);
    setPacket(null);
    setUploadForm(initialUploadForm);
    setError("");
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  async function handleUpload(event) {
    event.preventDefault();
    if (!result) return;
    if (!uploadForm.file) {
      setError("Choose a file before adding it to the underwriting packet.");
      return;
    }

    try {
      setUploading(true);
      setError("");
      const updatedPacket = await uploadDocument(result.id, uploadForm);
      setPacket(updatedPacket);
      setUploadForm((current) => ({ ...initialUploadForm, documentType: current.documentType }));
    } catch (err) {
      setError(err.message);
    } finally {
      setUploading(false);
    }
  }

  function openBrokerExport(url) {
    window.location.assign(url);
  }

  return (
    <main className="page-shell">
      <section className="panel hero-panel">
        <div className="hero-toolbar">
          <p className="eyebrow">CoverReady SMB</p>
          <button type="button" className="toolbar-button" onClick={() => setHelpOpen((current) => !current)}>
            {helpOpen ? "Close Help" : "Help"}
          </button>
        </div>
        <h1>Know what insurers need before they ask.</h1>
        <p className="lead">
          Get an insurance-readiness score, document checklist, mitigation roadmap, and broker-ready
          summary for a wellness coaching business before renewal.
        </p>
        <a className="button-link hero-link" href="#intake">
          Start Readiness Check
        </a>
        {helpOpen ? (
          <div className="help-drawer" aria-live="polite">
            <div className="mini-grid">
              <article>
                <strong>What this MVP does</strong>
                <p>Explains wellness-practice risk in plain English, flags likely coverage gaps, and helps assemble an underwriting packet.</p>
              </article>
              <article>
                <strong>Best for</strong>
                <p>Wellness coaches preparing for renewal, broker conversations, or a first-time insurance review.</p>
              </article>
              <article>
                <strong>How it translates</strong>
                <p>The intake uses wellness-coach language, then turns those answers into insurance-ready signals for broker and underwriting review.</p>
              </article>
            </div>
          </div>
        ) : null}
      </section>

      {error ? (
        <section className="panel error-panel">
          <strong>There’s something to fix:</strong> {error}
        </section>
      ) : null}

      {!result ? (
        <section className="panel form-panel" id="intake">
          <form onSubmit={handleSubmit} className="intake-form">
            <div className="section-header">
              <p className="eyebrow">Screen 1</p>
              <h2>Wellness coach intake</h2>
              <p>Answer in wellness-practice terms for a coaching business that works both online and in person, and the app will translate that into insurance-readiness categories.</p>
            </div>

            <section className="form-section">
              <h3>Owner and business basics</h3>
              <div className="grid two-up">
                <Field label="Your name" required>
                  <input value={form.respondent_name} onChange={(e) => updateRoot("respondent_name", e.target.value)} />
                </Field>
                <Field label="Email" required>
                  <input type="email" value={form.respondent_email} onChange={(e) => updateRoot("respondent_email", e.target.value)} />
                </Field>
                <Field label="Business name" required>
                  <input
                    value={form.business_profile.business_name}
                    onChange={(e) => updateSection("business_profile", "business_name", e.target.value)}
                  />
                </Field>
                <Field label="Business type">
                  <select
                    value={form.business_profile.business_type}
                    onChange={(e) => updateSection("business_profile", "business_type", e.target.value)}
                  >
                    <option value="service">Wellness coach / hybrid practice</option>
                    <option value="office">Mostly virtual coaching office</option>
                    <option value="retail">Mostly in-person wellness studio</option>
                    <option value="restaurant">Hospitality / event space</option>
                    <option value="other">Other</option>
                  </select>
                </Field>
                <Field label="Address" required>
                  <input
                    value={form.business_profile.address}
                    onChange={(e) => updateSection("business_profile", "address", e.target.value)}
                  />
                </Field>
                <Field label="City" required>
                  <input value={form.business_profile.city} onChange={(e) => updateSection("business_profile", "city", e.target.value)} />
                </Field>
                <Field label="Years in operation">
                  <input
                    type="number"
                    min="0"
                    value={form.business_profile.years_in_operation}
                    onChange={(e) => updateSection("business_profile", "years_in_operation", Number(e.target.value))}
                  />
                </Field>
                <Field label="Number of employees">
                  <input
                    type="number"
                    min="0"
                    value={form.business_profile.employee_count}
                    onChange={(e) => updateSection("business_profile", "employee_count", Number(e.target.value))}
                  />
                </Field>
                <Field label="Annual revenue range">
                  <select
                    value={form.business_profile.annual_revenue_range}
                    onChange={(e) => updateSection("business_profile", "annual_revenue_range", e.target.value)}
                  >
                    <option>Under $250k</option>
                    <option>$250k - $500k</option>
                    <option>$500k - $1M</option>
                    <option>$1M - $5M</option>
                    <option>Over $5M</option>
                  </select>
                </Field>
                <Field label="Practice space type">
                  <input
                    value={form.business_profile.building_type}
                    onChange={(e) => updateSection("business_profile", "building_type", e.target.value)}
                  />
                </Field>
                <Field label="Lease or own">
                  <select
                    value={form.business_profile.lease_or_own}
                    onChange={(e) => updateSection("business_profile", "lease_or_own", e.target.value)}
                  >
                    <option value="lease">Lease</option>
                    <option value="own">Own</option>
                    <option value="unknown">Unknown</option>
                  </select>
                </Field>
                <Field label="Current insurance status">
                  <input
                    value={form.business_profile.current_insurance_status}
                    onChange={(e) => updateSection("business_profile", "current_insurance_status", e.target.value)}
                  />
                </Field>
                <Field label="Renewal date">
                  <input
                    type="date"
                    value={form.business_profile.renewal_date}
                    onChange={(e) => updateSection("business_profile", "renewal_date", e.target.value)}
                  />
                </Field>
              </div>
            </section>

            <section className="form-section">
              <h3>Operations and exposure profile</h3>
              <div className="grid two-up checkbox-grid">
                <Checkbox
                  label="Practice keeps coaching equipment, supplies, or client-use items on site"
                  checked={form.business_profile.has_inventory}
                  onChange={(value) => updateSection("business_profile", "has_inventory", value)}
                />
                <Checkbox
                  label="Practice includes in-person sessions at a studio, rented room, or client-facing location"
                  checked={form.business_profile.storefront_dependent}
                  onChange={(value) => updateSection("business_profile", "storefront_dependent", value)}
                  hint="Keep this on if you offer any in-person coaching in addition to online sessions."
                />
                <Checkbox
                  label="Practice stores client information, intake forms, or online payment data"
                  checked={form.business_profile.stores_customer_data}
                  onChange={(value) => updateSection("business_profile", "stores_customer_data", value)}
                />
                <Checkbox
                  label="Practice offers higher-risk services that may need specialty liability review"
                  checked={form.business_profile.sells_alcohol}
                  onChange={(value) => updateSection("business_profile", "sells_alcohol", value)}
                  hint="Use this if sessions include modalities, events, or add-on services that may need extra underwriting review."
                />
              </div>
            </section>

            <section className="form-section">
              <h3>Current insurance and claims</h3>
              <div className="grid two-up checkbox-grid">
                <Checkbox
                  label="General liability coverage is in place for client sessions"
                  checked={form.insurance_profile.has_general_liability}
                  onChange={(value) => updateSection("insurance_profile", "has_general_liability", value)}
                />
                <Checkbox
                  label="Property coverage protects office equipment, supplies, or studio contents"
                  checked={form.insurance_profile.has_property_coverage}
                  onChange={(value) => updateSection("insurance_profile", "has_property_coverage", value)}
                />
                <Checkbox
                  label="Business interruption coverage is confirmed for lost in-person or online session income"
                  checked={form.insurance_profile.has_business_interruption}
                  onChange={(value) => updateSection("insurance_profile", "has_business_interruption", value)}
                />
                <Checkbox
                  label="Workers' compensation coverage is confirmed for staff or contractors, if needed"
                  checked={form.insurance_profile.has_workers_comp}
                  onChange={(value) => updateSection("insurance_profile", "has_workers_comp", value)}
                />
                <Checkbox
                  label="Cyber coverage is confirmed for client data, scheduling tools, or payments"
                  checked={form.insurance_profile.has_cyber_coverage}
                  onChange={(value) => updateSection("insurance_profile", "has_cyber_coverage", value)}
                />
                <Checkbox
                  label="Professional or specialty coverage is confirmed"
                  checked={form.insurance_profile.has_specialty_coverage}
                  onChange={(value) => updateSection("insurance_profile", "has_specialty_coverage", value)}
                  hint="This can include professional liability or other coverage tied to your coaching services."
                />
                <Field label="Prior claims / losses">
                  <select
                    value={form.insurance_profile.prior_claims}
                    onChange={(e) => updateSection("insurance_profile", "prior_claims", e.target.value)}
                  >
                    <option value="unknown">Unknown</option>
                    <option value="no">No</option>
                    <option value="yes">Yes</option>
                  </select>
                </Field>
                <div className="checkbox-stack">
                  <Checkbox
                    label="Claims history is documented clearly"
                    checked={form.insurance_profile.claims_documented}
                    onChange={(value) => updateSection("insurance_profile", "claims_documented", value)}
                  />
                  <Checkbox
                    label="Corrective actions were completed after claims"
                    checked={form.insurance_profile.corrective_actions_completed}
                    onChange={(value) => updateSection("insurance_profile", "corrective_actions_completed", value)}
                  />
                </div>
              </div>
            </section>

            <section className="form-section">
              <h3>Practice safety controls</h3>
              <div className="grid two-up checkbox-grid">
                <Checkbox
                  label="Fire extinguishers are present in the practice space"
                  checked={form.safety_profile.has_fire_extinguishers}
                  onChange={(value) => updateSection("safety_profile", "has_fire_extinguishers", value)}
                />
                <Checkbox
                  label="Fire extinguishers are inspected annually"
                  checked={form.safety_profile.fire_extinguishers_inspected_annually}
                  onChange={(value) => updateSection("safety_profile", "fire_extinguishers_inspected_annually", value)}
                />
                <Checkbox
                  label="Space or safety inspections are documented"
                  checked={form.safety_profile.has_safety_inspection}
                  onChange={(value) => updateSection("safety_profile", "has_safety_inspection", value)}
                />
                <Checkbox
                  label="Security cameras are installed"
                  checked={form.safety_profile.has_security_cameras}
                  onChange={(value) => updateSection("safety_profile", "has_security_cameras", value)}
                />
                <Checkbox
                  label="Alarm system is installed"
                  checked={form.safety_profile.has_alarm_system}
                  onChange={(value) => updateSection("safety_profile", "has_alarm_system", value)}
                />
                <Checkbox
                  label="Exterior lighting is in place"
                  checked={form.safety_profile.has_exterior_lighting}
                  onChange={(value) => updateSection("safety_profile", "has_exterior_lighting", value)}
                />
                <Checkbox
                  label="Known hazards in the practice space are still unresolved"
                  checked={form.safety_profile.has_known_property_hazards}
                  onChange={(value) => updateSection("safety_profile", "has_known_property_hazards", value)}
                />
                <Checkbox
                  label="Good maintenance and session-space upkeep practices are followed"
                  checked={form.safety_profile.good_maintenance_practices}
                  onChange={(value) => updateSection("safety_profile", "good_maintenance_practices", value)}
                />
                <Checkbox
                  label="Emergency procedures for clients or visitors are documented"
                  checked={form.safety_profile.emergency_procedures_documented}
                  onChange={(value) => updateSection("safety_profile", "emergency_procedures_documented", value)}
                />
              </div>
            </section>

            <section className="form-section">
              <h3>Practice documents available today</h3>
              <div className="checklist-grid">
                {Object.entries(form.document_status).map(([key, value]) => (
                  <Field key={key} label={key.replaceAll("_", " ")}>
                    <select value={value} onChange={(e) => updateSection("document_status", key, e.target.value)}>
                      <option value="uploaded">Available now</option>
                      <option value="missing">Missing</option>
                      <option value="not_applicable">Not applicable</option>
                    </select>
                  </Field>
                ))}
              </div>
            </section>

            <div className="actions">
              <button type="submit" disabled={submitting}>
                {submitting ? "Calculating readiness..." : "Generate wellness practice readiness score"}
              </button>
            </div>
          </form>
        </section>
      ) : (
        <section className="results-layout">
          <section className="panel results-panel">
            <div className="section-header">
              <p className="eyebrow">Screen 3</p>
              <h2>Readiness score dashboard</h2>
            </div>

            <div className={`score-banner ${bandTone(result.readiness_band)}`}>
              <div>
                <p className="muted-label">Insurance Readiness Score</p>
                <h3>{result.readiness_score} / 100</h3>
              </div>
              <div>
                <p className="muted-label">WDS Composite Index</p>
                <h3>{result.wds_index} / 100</h3>
              </div>
              <div>
                <p className="muted-label">Status</p>
                <h3>{result.readiness_band}</h3>
              </div>
            </div>

            <p className="disclaimer-banner">
              {result.disclaimer} Lower WDS means fewer weighted deficiencies across readiness categories.
            </p>

            <div className="grid category-grid">
              {result.category_breakdown.map((item) => (
                <article key={item.category} className="mini-stat">
                  <p>{item.category}</p>
                  <strong>
                    {item.score} / {item.max_score}
                  </strong>
                  <span>{item.normalized_score}% of category readiness</span>
                </article>
              ))}
            </div>

            <article className="insight-card">
              <p className="muted-label">Top risk drivers</p>
              <ul className="plain-list">
                {result.top_risk_drivers.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </article>
          </section>

          {report ? (
            <>
              <section className="panel report-panel">
                <div className="section-header">
                  <p className="eyebrow">Screen 4</p>
                  <h2>Prioritized mitigation roadmap</h2>
                </div>

                <p className="report-summary">{report.executive_summary}</p>
                <p className="muted-copy">{report.underwriting_readiness}</p>

                <div className="roadmap-grid">
                  {report.recommendations.map((item) => (
                    <article key={item.action} className="roadmap-card">
                      <div className="pill-row">
                        <span className={`pill priority-${item.priority.toLowerCase()}`}>{item.priority}</span>
                        <span className="pill neutral">{item.effort} effort</span>
                      </div>
                      <h3>{item.action}</h3>
                      <p>{item.why_it_matters}</p>
                      <strong>{item.expected_impact}</strong>
                    </article>
                  ))}
                </div>
              </section>

              <section className="panel report-panel">
                <div className="section-header">
                  <p className="eyebrow">Screen 5</p>
                  <h2>Underwriting checklist</h2>
                </div>

                {packet ? (
                  <>
                    <div className="split-header">
                      <div>
                        <p className="muted-label">Document readiness</p>
                        <h3>{packet.completion_percentage}% complete</h3>
                      </div>
                      <div className="packet-progress">
                        <span>
                          {packet.document_readiness_label} packet • {packet.packet_status}
                        </span>
                      </div>
                    </div>

                    <div className="checklist-results">
                      {packet.requirements.map((item) => (
                        <article key={item.key} className={`packet-requirement status-${item.status.toLowerCase()}`}>
                          <div className="split-header">
                            <strong>{item.label}</strong>
                            <span className="status-text">{item.status}</span>
                          </div>
                          <p>{item.description}</p>
                          <small>{item.why_it_matters}</small>
                        </article>
                      ))}
                    </div>
                  </>
                ) : null}
              </section>

              <section className="panel report-panel">
                <div className="section-header">
                  <p className="eyebrow">Screen 6</p>
                  <h2>Coverage gap flags</h2>
                </div>

                <div className="gap-grid">
                  {report.coverage_gap_flags.length ? (
                    report.coverage_gap_flags.map((item) => (
                      <article key={item.title} className="gap-card">
                        <h3>{item.title}</h3>
                        <p>{item.explanation}</p>
                        <strong>What to ask your broker</strong>
                        <p>{item.ask_broker}</p>
                      </article>
                    ))
                  ) : (
                    <article className="gap-card">
                      <h3>No major coverage gaps flagged</h3>
                      <p>The current intake did not flag a major gap, but a broker should still confirm limits and terms.</p>
                    </article>
                  )}
                </div>
              </section>

              <section className="panel report-panel">
                <div className="section-header">
                  <p className="eyebrow">Screen 7</p>
                  <h2>Broker-ready summary</h2>
                </div>

                <article className="insight-card">
                  <p className="muted-label">Broker summary</p>
                  <p>{report.broker_summary}</p>
                </article>

                <article className="insight-card">
                  <p className="muted-label">Broker discussion questions</p>
                  <ul className="plain-list">
                    {report.broker_discussion_questions.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </article>

                {packet ? (
                  <article className="insight-card">
                    <p className="muted-label">Add underwriting documents</p>
                    <form className="upload-form" onSubmit={handleUpload}>
                      <div className="grid two-up">
                        <Field label="Document type">
                          <select
                            value={uploadForm.documentType}
                            onChange={(e) => setUploadForm((current) => ({ ...current, documentType: e.target.value }))}
                          >
                            {packet.requirements.map((item) => (
                              <option key={item.key} value={item.key}>
                                {item.label}
                              </option>
                            ))}
                          </select>
                        </Field>
                        <Field label="Notes">
                          <input
                            value={uploadForm.notes}
                            onChange={(e) => setUploadForm((current) => ({ ...current, notes: e.target.value }))}
                            placeholder="Optional context for broker or underwriter"
                          />
                        </Field>
                      </div>
                      <Field label="Choose file">
                        <input
                          type="file"
                          onChange={(e) =>
                            setUploadForm((current) => ({
                              ...current,
                              file: e.target.files?.[0] || null,
                            }))
                          }
                        />
                        {uploadForm.file ? <small>Selected file: {uploadForm.file.name}</small> : <small>Select a file to enable packet upload.</small>}
                      </Field>
                      <div className="actions">
                        <button type="submit" disabled={uploading || !uploadForm.file}>
                          {uploading ? "Uploading..." : "Add to packet"}
                        </button>
                        <button type="button" className="button-link" onClick={() => openBrokerExport(getBrokerExportUrl(result.id))}>
                          Download broker PDF
                        </button>
                        <button
                          type="button"
                          className="button-link"
                          onClick={() => openBrokerExport(getBrokerExportPreviewUrl(result.id))}
                        >
                          Preview one-page summary
                        </button>
                      </div>
                    </form>
                  </article>
                ) : null}

                <div className="actions">
                  <button type="button" className="secondary" onClick={editResponses}>
                    Edit responses
                  </button>
                  <button type="button" className="secondary" onClick={startOver}>
                    Start over
                  </button>
                </div>
              </section>
            </>
          ) : null}
        </section>
      )}
    </main>
  );
}
