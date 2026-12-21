# Architecture Governance — BMAD module (`acg`)

A BMAD module that turns **selectable architecture standards** into a governance **contract** the `bmad-create-architecture` workflow adheres to — then checks conformance and exports **OSCAL** for audit.

Built on the ArcKit → BMAD bridge: a clause **catalog** (arc42, ArcKit principles/requirements, DORA, FCA Consumer Duty, PRA SS1/23, UK GDPR, EU AI Act) → an opinionated scenario **profile** → a governance **contract** + the `customize.toml` binding that makes the architect carry it for the whole run and be audited at completion.

## Contents

```
skills/
  module.yaml                 # canonical module definition (mirrored in acg-setup/assets/)
  module-help.csv             # canonical capability registry (_meta + skills, mirrored in acg-setup/assets/)
  acg-create-architecture-governance/   # the governance workflow skill
  acg-setup/                        # module setup (writes _bmad/ config)
```

`skills/module.yaml` and `skills/module-help.csv` are canonical; the copies under `skills/acg-setup/assets/` are kept byte-for-byte identical for standalone skill installs and enforced by the test suite.

Both skills follow the **agentskills.io** skill layout and BMAD Builder conventions.

## Install

This module depends on a BMAD project (BMAD core + the **BMM** module, since the governance skill binds to `bmad-create-architecture`).

### A. Via the BMAD installer (recommended)

BMAD installs custom modules from a git repo (cloned under `~/.bmad/cache/custom-modules/<host>/<owner>/<repo>/`, version resolved from git tags such as `v0.2.0`). Point the BMAD installer at `https://github.com/jheyworth/architecture-governance`.

> **Verify the exact flag before relying on it.** The installer supports URL/custom modules, but confirm the precise invocation (e.g. how the URL is supplied, channel/pin flags) against the current docs: https://docs.bmad-method.org/how-to/non-interactive-installation/ and the external/community-modules guidance. It is intentionally not quoted verbatim here because it was not pinned from source.

The installer places the skills where your AI tool discovers them **and** writes `{project-root}/_bmad/config.yaml` + `module-help.csv`. After install, run `acg-setup` if you need to (re)configure module values (shared settings go in `{project-root}/_bmad/config.yaml`; personal settings in `{project-root}/_bmad/config.user.yaml`). At activation, `acg-create-architecture-governance` reads config in order: `{project-root}/_bmad/config.yaml`, then `{project-root}/_bmad/config.user.yaml`, then `{project-root}/_bmad/bmm/config.yaml` only if present (falling back to `{project-root}/_bmad-output/planning-artifacts` for `planning_artifacts`).

### B. Manual (degraded, quick test)

Claude Code scans `.claude/skills/` one level deep, so copy the **skill folders themselves** (not the repo root) as direct children:

```
.claude/skills/acg-create-architecture-governance/
.claude/skills/acg-setup/
```

This makes them discoverable as agentskills.io skills, but **without** the `_bmad/` runtime the governance skill expects (`resolve_customization.py`, `config.yaml`) it runs only in fallback mode, and the `bmad-create-architecture` binding won't resolve unless BMM is installed.

## Profiles included

Five scenario profiles ship out of the box in `skills/acg-create-architecture-governance/assets/profiles/`:

- `regulated-fs-customer-app` (UK/EU regulated financial services customer app: DORA, FCA Consumer Duty, PRA SS1/23, UK GDPR, EU AI Act)
- `ai-high-risk` (High-risk AI systems under EU AI Act, ISO/IEC 42001, NIST AI RMF)
- `us-banking` (US regulated banking baseline)
- `devsecops-baseline` (Core engineering and DevSecOps security/architecture controls)
- `global-saas` (Multi-region SaaS baseline)

## Use

After install: run `acg-create-architecture-governance` (or `/arckit`-style invocation per your tool) to pick a profile, generate the contract + machine sidecar, and emit the binding. Then run `bmad-create-architecture`; the conformance check (`scripts/check_governance_conformance.py`) runs at completion with honest verdicts (`PASS`, `FAIL`, `WARN`, `NEEDS-EVIDENCE`, `NEEDS-REVIEW`, `NEEDS-TOOLING`, `EXEMPT`, `ERROR`, never a silent pass). Exemptions require a `reason`, `approver`, and future `expires` date; expired or malformed entries are ignored and reported. Staleness checking applies when clauses declare `derived_from` pointers to project artifacts (comparing `sha256` content hashes when present, and falling back to file modification time otherwise; shipped seed catalog clauses do not declare project-specific `derived_from` entries until layered via an overlay or contract). Tailored Rego clause `params` are passed via `--data`/`-d` as `data.params.<name>`. `scripts/oscal_export.py` exports an OSCAL 1.1.2 component-definition and assessment-results (where waived `EXEMPT` clauses are recorded as `not-satisfied` with reason `waived`, never `satisfied`).

## Testing

Install `pyyaml` and `pytest`, then run the suite from the repository root:

```bash
python3 -m pytest
```

## Status / roadmap

- Five scenario profiles ship in `v0.2.0`; additional domain profiles (e.g. `uk-public-sector`) can be added using the same catalog/profile schema.
- `enforcement_runtime` config var is declared and ready to wire into stub generation.
- OSCAL 1.1.2 output is validated against `compliance-trestle`'s OSCAL models (covered by an optional test in `test_oscal_export.py`); validate with `oscal-cli` before formal audit submission.
- External policy runtimes (`conftest`, `opa`, `archunit-ts`, `depcruise`, `archgate`) are shelled out to when installed and return `NEEDS-TOOLING` when absent; CI tests command construction and JSON payloads without installing those binaries.

MIT licensed.
