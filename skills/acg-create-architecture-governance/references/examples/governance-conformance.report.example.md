# Governance Conformance Report

- **Profile:** regulated-fs-customer-app
- **Contract generated:** 2026-05-31T00:00:00+00:00 (catalog 0.1.0)
- **Result:** ❌ BLOCKED (3 blocking)
- **Tally:** EXEMPT 1 · NEEDS-REVIEW 3 · NEEDS-TOOLING 1 · PASS 2

## Clauses

| | Clause | Sev | Runtime | Verdict | Detail |
|--|--------|-----|---------|---------|--------|
| 🟡 | AGC-STRUCT-001 Dependency direction | MUST | archunit-ts | EXEMPT | waived: Example waiver: greenfield project, layering rule lands in sprint 2 (approver jane.doe@example.com, expires 2028-06-01) |
| ✅ | AGC-STRUCT-002 Significant decisions recorded | MUST | manual-evidence | PASS | evidence reference found: ADR |
| 🔧 | AGC-SEC-003 Encryption everywhere | MUST | rego | NEEDS-TOOLING **(blocks)** | neither conftest nor opa found |
| ✅ | AGC-DATA-GDPR-001 DPIA before high-risk processing | MUST | manual-evidence | PASS | evidence reference found: DPIA |
| 🔍 | AGC-COMP-CD-001 Foreseeable-harm by design | MUST | manual-evidence | NEEDS-REVIEW **(blocks)** | no evidence anchor declared; manual review required |
| 🔍 | AGC-COMP-002 Concentration risk | MUST | none | NEEDS-REVIEW **(blocks)** | soft clause; no judge configured |
| 🔍 | AGC-AI-002 High-risk AI transparency | MAY | none | NEEDS-REVIEW | soft clause; no judge configured |

_Steering ≠ enforcement: NEEDS-* verdicts mark clauses the checker could not mechanically satisfy — they require evidence or review, not assumption._