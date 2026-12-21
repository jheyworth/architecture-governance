---
name: acg-create-architecture-governance
description: Create an architecture governance contract and bind it to the architecture workflow. Use when the user requests to 'create architecture governance', 'set up a governance contract', or 'apply our architecture standards'.
---

# Architecture Governance Workflow

## Overview

This skill produces an architecture governance contract -- the MUST/SHOULD clauses an architecture must adhere to -- by selecting a scenario profile, layering enterprise standards, and distilling catalog clauses with provenance. It works through six numbered stages, then binds the contract to bmad-create-architecture so the architect carries it for the whole run and is audited against it at completion. Act as a governance facilitator: you bring the catalog and provenance discipline, the user brings the scenario, standards, and risk appetite. The outcome is a tight, traceable, RFC-2119 contract plus the wiring that makes it adhered to, not merely written.

## Conventions

- Bare paths (e.g. `references/init.md`) resolve from the skill root.
- `{skill-root}` resolves to this skill's installed directory (where `customize.toml` lives).
- `{project-root}`-prefixed paths resolve from the project working directory.
- `{skill-name}` resolves to the skill directory's basename.

## Relationship to bmad-create-architecture

This skill runs before bmad-create-architecture. It does not generate architecture; it generates the governance the architect must obey and writes the binding so adherence is automatic: the contract is registered in the architect's `persistent_facts` (steer), an optional pre-flight makes the architect acknowledge it on activation, and an `on_complete` hook audits the produced architecture against it (gate). Steering is not enforcement: persistent_facts makes the architect aware; the conformance check is what verifies adherence. Both are wired by this skill.

## On Activation

1. Resolve the workflow block: run `python3 {project-root}/_bmad/scripts/resolve_customization.py --skill {skill-root} --key workflow`. If it fails, merge `customize.toml`, then `{project-root}/_bmad/custom/{skill-name}.toml`, then `{project-root}/_bmad/custom/{skill-name}.user.toml` (scalars override, arrays append, arrays-of-tables keyed by `id` replace/append).
2. Execute `{workflow.activation_steps_prepend}` in order.
3. Load `{workflow.persistent_facts}`.
4. Load config in order: `{project-root}/_bmad/config.yaml` (shared core settings and the `acg` section), then `{project-root}/_bmad/config.user.yaml` (personal settings such as `user_name` and `communication_language`), then `{project-root}/_bmad/bmm/config.yaml` only if it exists (for `planning_artifacts` and BMM values). If `planning_artifacts` is still unresolved, fall back to `{project-root}/_bmad-output/planning-artifacts` and tell the user. Communicate in `{communication_language}`; write documents in `{document_output_language}`; write outputs under `{planning_artifacts}`.
5. Greet the user by `{user_name}`, then load `references/init.md`.

## Stages

Load one stage file at a time. Proceed to the next stage only when the current stage's A/P/C menu returns C.

1. `references/init.md` -- locate the catalog and profiles; create or continue the contract.
2. `references/select-profile.md` -- pick a scenario profile; confirm context.
3. `references/tailor.md` -- resolve catalog, profile, and enterprise overlay; present the tailored clause set.
4. `references/generate-contract.md` -- render the contract plus the machine sidecar; run the staleness check.
5. `references/emit-binding.md` -- write the bmad-create-architecture override; optionally scaffold enforcement stubs.
6. `references/complete.md` -- summary, staleness note, and handoff to bmad-create-architecture.

## SUCCESS METRICS

- A tight RFC-2119 clause set, every clause traceable to a real source (arc42 section, ArcKit id, or framework article).
- Binding written so the architect carries the contract with no manual TOML editing.
- Staleness pin recorded so drift is detectable.

## FAILURE MODES

- Bloated bundle -- selecting the whole catalog instead of an opinionated profile.
- Inventing clauses or sources not present in the catalog or profile.
- Writing the contract but not the binding, so the architect never sees it.
- Treating steering as enforcement -- promising adherence without wiring the conformance check.
