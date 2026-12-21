# Governance Conformance Report

- **Profile:** regulated-fs-customer-app
- **Contract generated:** 2026-06-01T00:00:00+00:00 (catalog 0.2.0)
- **Result:** ❌ BLOCKED (12 blocking)
- **Tally:** EXEMPT 1 · NEEDS-REVIEW 10 · NEEDS-TOOLING 3 · PASS 2

## Clauses

| | Clause | Sev | Runtime | Verdict | Detail |
|--|--------|-----|---------|---------|--------|
| 🟡 | AGC-STRUCT-001 Dependency direction | MUST | archunit-ts | EXEMPT | waived: Example waiver: greenfield project, layering rule lands in sprint 2 (approver jane.doe@example.com, expires 2028-06-01) |
| ✅ | AGC-STRUCT-002 Significant decisions recorded | MUST | manual-evidence | PASS | evidence references found: ADR |
| 🔍 | AGC-STRUCT-003 Quality scenarios are measurable | SHOULD | none | NEEDS-REVIEW | soft clause; no judge configured |
| 🔍 | AGC-SEC-001 Authentication standard | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔧 | AGC-SEC-003 Encryption everywhere | MUST | rego | NEEDS-TOOLING **(blocks)** | neither conftest nor opa found |
| 🔧 | AGC-SEC-004 Secrets management | MUST | archgate | NEEDS-TOOLING **(blocks)** | archgate CLI not found |
| 🔧 | AGC-DATA-001 Data residency | MUST | rego | NEEDS-TOOLING **(blocks)** | neither conftest nor opa found |
| 🔍 | AGC-COMP-GDPR-001 DPIA before high-risk processing | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-RES-002 Recovery objectives defined and tested | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-OBS-001 Audit logging | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-COMP-001 ICT third-party register | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-COMP-002 Concentration risk | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-COMP-003 Major-incident reporting readiness | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-COMP-CD-001 Foreseeable-harm by design | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| ✅ | AGC-AI-001 Model inventory & human oversight | MUST | manual-evidence | PASS | evidence references found: factsheet, ADR |
| 🔍 | AGC-AI-002 High-risk AI transparency | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |

_Steering ≠ enforcement: NEEDS-* verdicts mark clauses the checker could not mechanically satisfy — they require evidence or review, not assumption._