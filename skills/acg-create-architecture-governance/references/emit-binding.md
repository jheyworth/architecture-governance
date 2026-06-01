# Step 5: Emit the Binding (and optional enforcement stubs)

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- This is what makes the contract ADHERED TO rather than ignored. Do not skip.
- Never hand the user raw TOML to paste — write the file.

## TASK
1. Write `{project-root}/_bmad/custom/{workflow.bind_target_skill}.toml` from
   `{skill-root}/assets/bmad-create-architecture.toml` (the binding template), filling:
   - `persistent_facts += "file:{project-root}/**/architecture-governance.md"`
   - `activation_steps_prepend += ["{project-root}/_bmad/custom/preflight-governance-ack.md"]` (a generated pre-flight that makes the architect acknowledge the contract)
   - `on_complete = "python3 {project-root}/_bmad/scripts/check_governance_conformance.py --contract {planning_artifacts}/architecture-governance.md --architecture {planning_artifacts}/architecture.md"`
   - If a team file already exists, MERGE (append arrays) rather than overwrite.
2. If `{workflow.emit_enforcement_stubs}` is true, for each clause with `enforcement:`:
   - `archunit-ts` → scaffold `tests/arch/<check_ref>` with a failing-by-default rule and a TODO.
   - `rego` → scaffold `policy/<check_ref>` with the parameterised input contract (e.g. approved_regions).
   - `archgate` → scaffold the `ARCH-*.md` + `.rules.ts` pair.
   - Tie `blocks_merge: true` clauses to CI exit-1.
3. Tell the user exactly which files were written/merged. Present A/P/C. On C → `stepsCompleted: [1,2,3,4,5]`, load `references/complete.md`.

## Progression

Proceed to the next stage only when the user selects **C** (Continue). Do not advance otherwise.
