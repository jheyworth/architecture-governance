---
workflowType: 'architecture-governance'
status: 'complete'
profile: 'regulated-fs-customer-app'
catalogVersion: '0.2.0'
boundTo: 'bmad-create-architecture'
generatedAt: '2026-06-01T00:00:00+00:00'
stepsCompleted: [1,2,3,4,5,6]
---

# Architecture Governance Contract: Regulated FS, Customer-Facing Application

> **This contract STEERS the architecture workflow.** The architect carries it on every
> step. **MUST** clauses are hard constraints; a conformance check audits the produced
> `architecture.md` at completion. Steering is not enforcement: adherence is verified, not assumed.

## Scope & Provenance

- **Scenario / use case:** regulated-fs
- **Jurisdictions:** UK, EU
- **Default criticality:** high
- **AI in scope:** true
- **Frameworks:** FCA-Consumer-Duty (mandatory), PRA-SS1/23 (mandatory), DORA (mandatory), UK-GDPR (mandatory), EU-AI-Act (conditional), NCSC-CAF (conditional)
- **Derived from catalog version:** 0.2.0

## Standing Facts (carried by the architect)

- This is a regulated UK/EU financial services, customer-facing system.
- Customer personal and financial data is in scope; default data criticality is HIGH.
- FCA Consumer Duty applies: design must evidence good outcomes and avoid foreseeable harm.

## Clauses

### Structure

#### AGC-STRUCT-001: Dependency direction `MUST`
> Inner/domain layers MUST NOT import outer/infrastructure layers; no cyclic dependencies between modules.
- **Source:** arc42, §5 Building Block View (v9)
- **arc42 section:** §5
- **Enforcement:** archunit-ts (`rules/layered-architecture.ts`; blocks merge)

#### AGC-STRUCT-002: Significant decisions recorded `MUST`
> Every architecturally-significant decision MUST be captured as an ADR (MADR) and linked from the architecture document.
- **Source:** arc42, §9 Architecture Decisions (v9)
- **arc42 section:** §9
- **Enforcement:** manual-evidence (ADR exists and is referenced in architecture.md)

#### AGC-STRUCT-003: Quality scenarios are measurable `SHOULD`
> Each quality requirement MUST be a measurable scenario (stimulus, response, measure) — no unquantified adjectives.
- **Source:** arc42, §10 Quality Requirements (v9)
- **arc42 section:** §10

### Security

#### AGC-SEC-001: Authentication standard `MUST`
> All identities MUST authenticate via the approved IdP (no bespoke credential stores); MFA MUST be enforced for privileged access.
- **Source:** ISO/IEC 27001, A.8 / IAM
- **arc42 section:** §8
- **OSCAL:** NIST-800-53 IA-2

#### AGC-SEC-003: Encryption everywhere `MUST`
> Data at rest MUST use customer-managed keys; data in transit MUST use TLS 1.2+; no plaintext PII in logs.
- **Source:** ISO/IEC 27001, A.8.24 Cryptography
- **arc42 section:** §8
- **Enforcement:** rego (`policy/encryption-at-rest.rego`; blocks merge)
- **OSCAL:** NIST-800-53 SC-13

#### AGC-SEC-004: Secrets management `MUST`
> Secrets MUST be sourced from the approved secrets manager at runtime and MUST NOT appear in source, config, or images.
- **Source:** ISO/IEC 27001, A.8.24
- **arc42 section:** §8
- **Enforcement:** archgate (`ARCH-SEC-004-secrets.rules.ts`; blocks merge)

### Data

#### AGC-DATA-001: Data residency `MUST` *(tailored)*
> In-scope personal data MUST reside in the approved region(s); processing outside them requires an approved transfer mechanism.
- **Source:** Data sovereignty, Residency
- **arc42 section:** §7
- **Enforcement:** rego (`policy/data-residency.rego`; blocks merge; params: {'approved_regions': ['eu-west-2', 'eu-west-1']})
- **OSCAL:** ISO-27001 A.5.31

### Compliance

#### AGC-COMP-GDPR-001: DPIA before high-risk processing `MUST`
> High-risk processing MUST have an approved DPIA before the architecture is baselined.
- **Source:** UK/EU GDPR, Article 35
- **arc42 section:** §2

#### AGC-COMP-001: ICT third-party register `MUST`
> Every ICT third-party supporting an in-scope service MUST be in the Register of ICT Arrangements with criticality assessed.
- **Source:** DORA, Article 28
- **arc42 section:** §7

#### AGC-COMP-002: Concentration risk `MUST` *(tailored)*
> The architecture MUST avoid undue concentration on a single ICT provider for tier-1 services without a documented exit plan.
- **Source:** DORA, Article 29
- **arc42 section:** §4

#### AGC-COMP-003: Major-incident reporting readiness `MUST`
> The design MUST support detection, classification, and reporting of major ICT incidents within regulatory timelines.
- **Source:** DORA, Articles 17-23
- **arc42 section:** §6

#### AGC-COMP-CD-001: Foreseeable-harm by design `MUST`
> Customer-facing journeys MUST avoid foreseeable harm and evidence good outcomes (no dark patterns, accessible, intelligible).
- **Source:** FCA Consumer Duty, PRIN 2A
- **arc42 section:** §1

### Resilience

#### AGC-RES-002: Recovery objectives defined and tested `MUST`
> RTO and RPO MUST be defined per service tier and the DR approach validated; no single-region SPOF for tier-1 services.
- **Source:** ISO 22301 / WAF Reliability, RTO/RPO
- **arc42 section:** §7

### Observability

#### AGC-OBS-001: Audit logging `MUST`
> Security-relevant and customer-impacting events MUST be logged immutably with defined retention; logs MUST exclude plaintext PII.
- **Source:** ISO/IEC 27001, Logging
- **arc42 section:** §8
- **OSCAL:** NIST-800-53 AU-2

### Ai

#### AGC-AI-001: Model inventory & human oversight `MUST`
> Every ML/GenAI component MUST be in the model inventory with an owner, validation record, and human-oversight mechanism for material decisions.
- **Source:** ISO/IEC 42001, AI management system
- **arc42 section:** §5
- **Enforcement:** manual-evidence (model factsheet + validation ADR)

#### AGC-AI-002: High-risk AI transparency `MUST` *(tailored)*
> High-risk AI MUST provide logging, transparency, and explainability sufficient for EU AI Act Articles 13-14.
- **Source:** EU AI Act, Articles 13-14 (2024)
- **arc42 section:** §8

## Traceability Matrix

| Clause | Sev | arc42 | Source | Enforced by |
|--------|-----|-------|--------|-------------|
| AGC-STRUCT-001 | MUST | §5 | arc42 §5 Building Block View | archunit-ts |
| AGC-STRUCT-002 | MUST | §9 | arc42 §9 Architecture Decisions | manual-evidence |
| AGC-STRUCT-003 | SHOULD | §10 | arc42 §10 Quality Requirements | none |
| AGC-SEC-001 | MUST | §8 | ISO/IEC 27001 A.8 / IAM | none |
| AGC-SEC-003 | MUST | §8 | ISO/IEC 27001 A.8.24 Cryptography | rego |
| AGC-SEC-004 | MUST | §8 | ISO/IEC 27001 A.8.24 | archgate |
| AGC-DATA-001 | MUST | §7 | Data sovereignty Residency | rego |
| AGC-COMP-GDPR-001 | MUST | §2 | UK/EU GDPR Article 35 | none |
| AGC-RES-002 | MUST | §7 | ISO 22301 / WAF Reliability RTO/RPO | none |
| AGC-OBS-001 | MUST | §8 | ISO/IEC 27001 Logging | none |
| AGC-COMP-001 | MUST | §7 | DORA Article 28 | none |
| AGC-COMP-002 | MUST | §4 | DORA Article 29 | none |
| AGC-COMP-003 | MUST | §6 | DORA Articles 17-23 | none |
| AGC-COMP-CD-001 | MUST | §1 | FCA Consumer Duty PRIN 2A | none |
| AGC-AI-001 | MUST | §5 | ISO/IEC 42001 AI management system | manual-evidence |
| AGC-AI-002 | MUST | §8 | EU AI Act Articles 13-14 | none |

## Adherence

- **Design time:** registered in `bmad-create-architecture` `persistent_facts`; acknowledged on activation.
- **Completion:** `check_governance_conformance.py` audits `architecture.md` against MUST clauses.
- **Staleness:** regenerate if any `derived_from` artifact changes after 2026-06-01T00:00:00+00:00.
