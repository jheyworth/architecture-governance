# Step 2: Select Scenario Profile

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- Read fully. Do not invent profiles or clauses.

## TASK
1. Present the available profiles and a "bare catalog (no profile)" option. Ask the user to choose.
2. Load the chosen profile. Echo its `context` back for confirmation:
   - use_case, default_criticality, domains, `ai_in_scope`, jurisdictions.
   - If `ai_in_scope: false`, note that AGC-AI-* and EU AI Act clauses will be dropped.
3. Confirm the framework set the profile declares (mandatory vs applies_when).
4. Present A/P/C.
   - A → `bmad-advanced-elicitation` to probe scenario fit (e.g. "is payments actually in scope?").
   - P → `bmad-party-mode` for multi-perspective scoping.
   - C → record selection in frontmatter, update `stepsCompleted: [1,2]`, load `references/tailor.md`.