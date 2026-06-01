---
workflowType: 'architecture-governance'
status: 'complete'
profile: 'regulated-fs-customer-app'
catalogVersion: '0.1.0'
boundTo: 'bmad-create-architecture'
generatedAt: '2026-05-31'
stepsCompleted: [1,2,3,4,5,6]
---

# Architecture Governance Contract — Regulated FS, Customer-Facing Application

> **This contract STEERS the architecture workflow.** The architect carries it on every
> step. **MUST** clauses are hard constraints; a conformance check audits the produced
> `architecture.md` at completion. Steering ≠ enforcement — adherence is verified, not assumed.

## Scope & Provenance

- **Scenario / use case:** regulated-fs
- **Jurisdictions:** UK, EU
- **Default criticality:** high
- **AI in scope:** true
- **Frameworks:** FCA Consumer Duty (mandatory), PRA SS1/23 (mandatory), DORA (mandatory), UK GDPR (mandatory), EU AI Act (applies — AI in scope), NCSC CAF
- **Derived from catalog version:** 0.1.0

## Standing Facts (carried by the architect)

- This is a regulated UK/EU financial services, customer-facing system.
- Customer personal and financial data is in scope; default data criticality is HIGH.
- FCA Consumer Duty applies: design must evidence good outcomes and avoid foreseeable harm.

## Clauses

### Structure

#### AGC-STRUCT-001 — Dependency direction `MUST`
> Inner/domain layers MUST NOT import from outer/infrastructure layers; no cyclic dependencies.
- **Source:** arc42 — §5 Building Block View (v9)
- **arc42 section:** §5
- **Enforcement:** archunit-ts → `rules/layered-architecture.ts` (blocks merge)

#### AGC-STRUCT-002 — Significant decisions recorded `MUST`
> Every architecturally-significant decision MUST be captured as an ADR (MADR) and linked.
- **Source:** arc42 — §9 Architecture Decisions (v9)
- **Traces to:** ARC-001-ADR / ADR register
- **Enforcement:** manual-evidence — ADR exists and is referenced in architecture.md

### Security

#### AGC-SEC-003 — Encryption everywhere `MUST`
> Data at rest MUST use customer-managed keys; in transit TLS 1.2+; no plaintext PII in logs.
- **Source:** ArcKit-PRIN — Principle 4 / Mandatory Controls
- **Traces to:** ARC-001-REQ / NFR-SEC-003 Data Encryption
- **Enforcement:** rego → `policy/encryption-at-rest.rego` (blocks merge)
- **OSCAL:** NIST-800-53 SC-13

#### AGC-SEC-004 — Secrets management `MUST`
> Secrets MUST come from the approved secrets manager at runtime; never in source/config/images.
- **Source:** ArcKit-PRIN — Principle 4 / Mandatory Controls
- **Traces to:** ARC-001-REQ / NFR-SEC-004 Secrets Management
- **Enforcement:** archgate → `ARCH-SEC-004-secrets.rules.ts` (blocks merge)

### Data

#### AGC-DATA-001 — Data residency `MUST`
> In-scope personal data MUST reside in [eu-west-2, eu-west-1]; cross-border transfer needs SCC/IDTA.
- **Source:** ArcKit-PRIN — Principle 6 Data Sovereignty & Governance
- **Enforcement:** rego → `policy/data-residency.rego` (blocks merge; params: approved_regions=[eu-west-2, eu-west-1])
- **OSCAL:** ISO-27001 A.5.31

#### AGC-DATA-GDPR-001 — DPIA before high-risk processing `MUST`
> High-risk processing MUST have an approved DPIA before the architecture is baselined.
- **Source:** UK-GDPR — Article 35
- **Traces to:** ARC-001-DPIA / ICO 9-criteria screening
- **Enforcement:** manual-evidence — DPIA linked, residual risk accepted

### Resilience

#### AGC-RES-002 — Recovery objectives defined and tested `MUST`
> RTO/RPO MUST be defined per tier; DR validated; no single-region SPOF for tier-1.
- **Source:** ArcKit-PRIN — Principle 2 Resilience & Fault Tolerance
- **Traces to:** ARC-001-REQ / NFR-A-002 Disaster Recovery

### Observability

#### AGC-OBS-001 — Audit logging `MUST`
> Security-relevant and customer-impacting events MUST be logged immutably; no plaintext PII.
- **Source:** ArcKit-PRIN — Principle 5 / Log Retention
- **Traces to:** ARC-001-REQ / NFR-C-002 Audit Logging
- **OSCAL:** NIST-800-53 AU-2

### Compliance

#### AGC-COMP-001 — ICT third-party register `MUST`
> Every ICT third-party supporting an in-scope service MUST be in the Register of ICT Arrangements.
- **Source:** DORA — Article 28
- **Traces to:** ARC-001-DORA / §5.1 Register of ICT Arrangements
- **Enforcement:** manual-evidence — register entry per third-party in deployment view

#### AGC-COMP-002 — Concentration risk `MUST`  *(tailored: should → must)*
> No undue concentration on a single ICT provider for tier-1 without a documented exit plan.
- **Source:** DORA — Article 29

#### AGC-COMP-003 — Major-incident reporting readiness `MUST`
> Design MUST support detection/classification/reporting of major ICT incidents within DORA timelines.
- **Source:** DORA — Articles 17-23

#### AGC-COMP-CD-001 — Foreseeable-harm by design `MUST`
> Customer journeys MUST avoid foreseeable harm and evidence good outcomes (no dark patterns, accessible).
- **Source:** FCA Consumer Duty — PRIN 2A
- **Enforcement:** manual-evidence — outcomes mapped in stakeholder analysis + UX sign-off

### AI

#### AGC-AI-001 — Model inventory & human oversight `MUST`
> Every ML/GenAI component MUST be in the model inventory with owner, validation record, human oversight.
- **Source:** PRA SS1/23 — Model Risk Management Principles 1-5
- **Enforcement:** manual-evidence — model factsheet + validation ADR
- **OSCAL:** EU-AI-Act Art.14

#### AGC-AI-002 — High-risk AI transparency `MUST`  *(tailored: should → must)*
> High-risk AI MUST provide logging/transparency/explainability sufficient for Art 13/14.
- **Source:** EU AI Act — Articles 13-14 (2024)
- **Traces to:** ARC-001-EU-AI-ACT / obligations mapping

## Traceability Matrix

| Clause | Sev | arc42 § | Source | Traces to | Enforced by |
|--------|-----|---------|--------|-----------|-------------|
| AGC-STRUCT-001 | MUST | §5 | arc42 §5 | — | archunit-ts |
| AGC-STRUCT-002 | MUST | §9 | arc42 §9 | ARC-001-ADR | manual-evidence |
| AGC-SEC-003 | MUST | §8 | ArcKit PRIN P4 | NFR-SEC-003 | rego |
| AGC-SEC-004 | MUST | §8 | ArcKit PRIN P4 | NFR-SEC-004 | archgate |
| AGC-DATA-001 | MUST | §7 | ArcKit PRIN P6 | — | rego |
| AGC-DATA-GDPR-001 | MUST | §2 | UK GDPR Art 35 | ARC-001-DPIA | manual-evidence |
| AGC-RES-002 | MUST | §7 | ArcKit PRIN P2 | NFR-A-002 | — |
| AGC-OBS-001 | MUST | §8 | ArcKit PRIN P5 | NFR-C-002 | — |
| AGC-COMP-001 | MUST | §7 | DORA Art 28 | ARC-001-DORA | manual-evidence |
| AGC-COMP-002 | MUST | §4 | DORA Art 29 | — | — |
| AGC-COMP-003 | MUST | §6 | DORA Art 17-23 | — | — |
| AGC-COMP-CD-001 | MUST | §1 | FCA Consumer Duty | — | manual-evidence |
| AGC-AI-001 | MUST | §5 | PRA SS1/23 | — | manual-evidence |
| AGC-AI-002 | MUST | §8 | EU AI Act 13-14 | ARC-001-EU-AI-ACT | — |

## Adherence

- **Design time:** registered in `bmad-create-architecture` `persistent_facts`; acknowledged on activation.
- **Completion:** `check_governance_conformance.py` audits `architecture.md` against MUST clauses.
- **Staleness:** regenerate if any `derived_from` artifact is newer than 2026-05-31.
