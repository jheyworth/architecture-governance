# Step 5: Emit the Binding (and optional enforcement stubs)

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- This is what makes the contract ADHERED TO rather than ignored. Do not skip.
- Never hand the user raw TOML or manual setup steps to paste: write every referenced file so nothing in the binding points at a missing path.

## TASK
1. Copy `{skill-root}/scripts/check_governance_conformance.py` to `{project-root}/_bmad/scripts/check_governance_conformance.py` (creating parent directories as needed).
2. Render `{project-root}/_bmad/custom/steps/preflight-governance-ack.md` from `{skill-root}/assets/preflight-governance-ack.template.md`.
3. If `{project-root}/_bmad/custom/governance-exemptions.json` does not already exist, copy `{skill-root}/assets/governance-exemptions.example.json` there (and remind the user to edit or replace the example entry; every exemption requires `reason`, `approver`, and a future `expires` date).
4. Write `{project-root}/_bmad/custom/{workflow.bind_target_skill}.toml` from `{skill-root}/assets/bmad-create-architecture.toml` (the binding template), matching every path and argument verbatim:
   - `persistent_facts += ["file:{project-root}/**/architecture-governance.md"]`
   - `activation_steps_prepend += ["{project-root}/_bmad/custom/steps/preflight-governance-ack.md"]`
   - `on_complete = "python3 {project-root}/_bmad/scripts/check_governance_conformance.py --clauses {planning_artifacts}/architecture-governance.clauses.json --architecture {planning_artifacts}/architecture.md --contract {planning_artifacts}/architecture-governance.md --project-root {project-root} --exemptions {project-root}/_bmad/custom/governance-exemptions.json --report {planning_artifacts}/governance-conformance.md"`
   - If a team file already exists, MERGE (append arrays) rather than overwrite.
5. If `{workflow.emit_enforcement_stubs}` is true, for each clause with `enforcement:`:
   - `archunit-ts` -> scaffold `tests/arch/<check_ref>` with a failing-by-default rule and a TODO.
   - `rego` -> scaffold `policy/<check_ref>`. Tailored clause `params` (e.g. `approved_regions`) are passed automatically at check time via `--data`/`-d` and exposed to the policy as `data.params.<name>`.
   - `archgate` -> scaffold the `ARCH-*.md` + `.rules.ts` pair.
   - Tie `blocks_merge: true` clauses to CI exit-1.
6. List every file written, copied, or merged (script, preflight step, exemptions file if created, TOML binding, and any stubs). Present A/P/C. On C -> `stepsCompleted: [1,2,3,4,5]`, load `references/complete.md`.

## Progression

Proceed to the next stage only when the user selects **C** (Continue). Do not advance otherwise.
