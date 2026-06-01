# Step 4: Generate the Governance Contract

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- Render from `{skill-root}/assets/architecture-governance.template.md`. Do not freehand.
- Every clause keeps its provenance. No clause without a source.

## TASK
1. Populate the template:
   - Header: profile id/title, framework set, jurisdictions, criticality, generated-at, catalog_version (the staleness pin).
   - Persistent facts: profile.persistent_facts + any from overlay.
   - Clauses grouped by domain. For each: id, RFC-2119 statement, severity badge (MUST/SHOULD/MAY), source (framework + ref), derived_from (ArcKit ids), arc42 section, and enforcement (kind + blocks_merge) if present.
   - Traceability matrix: clause id → arc42 section → ArcKit artifact/field.
2. Write the human contract to `{planning_artifacts}/architecture-governance.md` (append-only build).
2b. ALSO emit the MACHINE SIDECAR `{planning_artifacts}/architecture-governance.clauses.json` — the
    resolved clause set (id, severity, statement, derived_from, enforcement, generatedAt, catalogVersion).
    The conformance checker reads the sidecar, NOT the markdown. Keep them in lockstep.
3. Present the rendered contract and A/P/C. On C → update `stepsCompleted: [1,2,3,4]`, load `references/emit-binding.md`.

## Progression

Proceed to the next stage only when the user selects **C** (Continue). Do not advance otherwise.
