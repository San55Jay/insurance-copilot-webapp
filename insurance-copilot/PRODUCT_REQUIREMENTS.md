# Product Requirements

## Product Name

Urban Business Insurance Readiness Platform

## Product Goal

Help small urban businesses understand how insurers may evaluate them, improve their insurance readiness, and prepare broker- and underwriter-friendly materials before renewal or submission.

## Primary Users

- small business owners in dense urban environments
- insurance brokers serving SMB accounts
- program operators or advisors helping businesses improve readiness

## Core User Problems

1. Business owners do not understand how insurers evaluate property and operational risk.
2. Owners cannot easily tell what is hurting their insurance eligibility or pricing.
3. Required underwriting documentation is fragmented or unavailable.
4. Coverage gaps are often discovered too late, especially near renewal.
5. Insurance language is too technical for many first-time buyers.

## MVP Scope

### 1. Insurance Readiness Assessment

The system must:

- present a guided questionnaire in plain language
- score responses using weighted business-readiness logic
- group results into meaningful readiness categories
- return a readiness band and numeric score

### 2. Actionable Guidance

The system must:

- explain weakest areas in non-technical language
- provide a prioritized action plan
- show category-level breakdowns

### 3. Broker-Friendly Output

The system must:

- generate an executive summary
- generate a concise broker summary
- indicate whether the business appears submission-ready or needs remediation

### 4. Assessment Persistence

The system must:

- store respondent and company details
- persist response history and scoring outputs
- support future comparison over time

## Functional Requirements

1. Users can enter profile details and complete the full assessment.
2. Every question requires one response before submission.
3. The backend validates that all required questions were answered exactly once.
4. The backend computes a weighted readiness score.
5. The backend assigns a readiness band based on configured thresholds.
6. The backend returns category-level scoring breakdowns.
7. The backend returns a plain-language report with action-plan items.
8. The frontend displays the score, readiness band, weakest area, strongest area, and recommended next steps.

## Non-Functional Requirements

- core API responses should be fast enough to feel immediate for a small questionnaire flow
- the product should use plain-language copy suitable for non-expert users
- the architecture should support future additions like document upload, multilingual support, and PDF export

## Deferred Requirements

- authentication and role-based access
- document upload and extraction
- PDF generation
- renewal gap analysis against current policies
- multilingual content
- broker portal and dashboard analytics

## Acceptance Criteria

1. A user can complete the assessment without leaving the main flow.
2. The system stores the assessment and returns a readiness score with zero calculation drift from the backend formula.
3. The result includes a plain-language executive summary and at least three suggested next steps.
4. The result includes a broker-facing summary suitable for handoff.
5. The seeded questionnaire reflects the urban SMB insurance-readiness use case instead of generic enterprise risk scoring.
