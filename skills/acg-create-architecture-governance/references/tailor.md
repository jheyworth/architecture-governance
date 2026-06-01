# Step 3: Resolve & Tailor

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- Resolution order is fixed: catalog (base) → profile (team) → enterprise overlay (user).
- Merge semantics match BMAD: scalars override, arrays append, clause `tailor` overrides win.

## TASK
1. Resolve the clause set:
   - Start from `profile.include` ids → pull each clause from the catalog.
   - Apply `profile.tailor` (e.g. severity should→must, params like approved_regions).
   - Drop clauses whose `applicability` excludes the profile context (e.g. AI clauses when `ai_in_scope: false`).
   - Merge `enterprise_overlay` if the file exists: new clause ids append; matching ids override.
2. STALENESS CHECK: confirm `profile.catalog_version` matches the catalog's `catalog_version`. If not, warn loudly and ask whether to proceed or regenerate.
3. Present the resolved, tailored clause table: `id · title · severity · source · enforcement.kind`.
4. Present A/P/C. On C → update `stepsCompleted: [1,2,3]`, load `references/generate-contract.md`.

## Progression

Proceed to the next stage only when the user selects **C** (Continue). Do not advance otherwise.
