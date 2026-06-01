# Architecture Governance for BMAD — generator skill + catalog + profiles

A bespoke, agentskills.io-compliant skill pair concept for BMAD v6.8 that turns
selectable architecture standards into a governance contract the
`bmad-create-architecture` workflow adheres to — without forking BMAD.

## The chain

```
catalog (superset of clauses)
   └─ profile (opinionated scenario bundle: select + tailor)
        └─ enterprise overlay (org's own standards)
              └─ [acg-create-architecture-governance skill]
                    ├─ architecture-governance.md   (the contract — human + auditor artifact)
                    ├─ _bmad/custom/bmad-create-architecture.toml  (the binding — STEER + GATE)
                    └─ enforcement stubs (archunit-ts / rego / archgate)  (optional runtime layer)
                          ↓
                    bmad-create-architecture  (architect carries contract every step)
                          ↓
                    check_governance_conformance.py  (audits architecture.md at completion)
```

Tiering deliberately mirrors **OSCAL** (catalog → profile → tailoring) **and** BMAD's
own `customize.toml` **base → team → user** merge — same semantics, so nothing new to learn.

## Files

| Path | What it is |
|------|------------|
| `schema/architecture-governance-catalog.schema.yaml` | Clause schema (id, RFC-2119 statement, severity, source/provenance, derived_from, applicability, enforcement, optional OSCAL mapping). |
| `catalog/architecture-governance-catalog.yaml` | Seed catalog (~16 clauses) sourced from arc42 §-numbers, ArcKit PRIN "Validation Gates"/NFR ids, DORA, FCA Consumer Duty, PRA SS1/23, UK GDPR, EU AI Act. |
| `profiles/regulated-fs-customer-app.profile.yaml` | Worked scenario bundle — selects + tailors clauses, sets framework set + criticality, AI toggle, enterprise-overlay slot. |
| `acg-create-architecture-governance/SKILL.md` | The generator skill (BMAD micro-file conventions). |
| `acg-create-architecture-governance/customize.toml` | Its `[workflow]` surface (catalog/profile paths, bind target, stub toggle). |
| `acg-create-architecture-governance/steps/` | 6 micro-step files (init → select → tailor → generate → bind → complete). |
| `.../scripts/resolve_profile.py` | Reference resolver: catalog + profile + overlay → `architecture-governance.clauses.json` sidecar. |
| `.../scripts/check_governance_conformance.py` | Conformance auditor: sidecar + architecture.md → Markdown/JSON report + CI exit code. Runtime-neutral dispatch. |
| `.../scripts/oscal_export.py` | OSCAL 1.1.2 exporter: sidecar → component-definition; checker report → assessment-results. |
| `acg-create-architecture-governance/templates/architecture-governance.template.md` | Contract template rendered at step 4. |
| `acg-create-architecture-governance/templates/bmad-create-architecture.toml` | The binding the skill emits (persistent_facts glob + pre-flight + on_complete gate). |
| `examples/architecture-governance.regulated-fs.example.md` | A fully rendered contract for the FS profile. |

## Grounding (real sources, not invented)

- **arc42 v9** section numbers (§5 Building Block, §8 Cross-cutting, §9 Decisions, §10 Quality).
- **ArcKit** `architecture-principles-template.md` — per-principle **Validation Gates** field is the
  enforcement hook; Principle 4 (Security by Design, NON-NEGOTIABLE), P2 Resilience, P5 Observability,
  P6 Data Sovereignty. `requirements-template.md` NFR ids (NFR-SEC-001/003/004, NFR-A-002, NFR-C-002).
- **ArcKit** ships `eu-dora-template.md` and `eu-ai-act-template.md` — DORA Articles 28/29/17-23 and
  EU AI Act 13/14 clauses map to real template sections.
- **BMAD v6.8** `bmad-create-architecture/customize.toml` extension points: `persistent_facts` (file: globs),
  `activation_steps_prepend`, `on_complete` — the binding uses exactly these, no fork.

## Runnable chain (verified end-to-end)

```
resolve_profile.py   catalog.yaml + profile.yaml      -> architecture-governance.clauses.json
check_governance...  clauses.json + architecture.md   -> governance-conformance.md (+ results.json, exit code)
oscal_export.py cd   clauses.json                     -> oscal-component-definition.json
oscal_export.py sar  results.json + clauses.json      -> oscal-assessment-results.json
```
See `examples/oscal-*.example.json` for real generated OSCAL (NIST 800-53 + ISO 27001 + EU AI Act sources).
Validate with `oscal-cli` or `compliance-trestle` before audit use.

## What's deliberately left as next steps

- `preflight-governance-ack.md` (generated pre-flight step) — one-paragraph stub to add.
- `check_governance_conformance.py` — the conformance auditor (deterministic clauses by rule, soft
  clauses by LLM-judgement). Could wrap ArchUnitTS/OPA, or adopt Archgate as the runtime.
- Profiles for uk-public-sector and internal-tool to prove the bundle model generalises.
