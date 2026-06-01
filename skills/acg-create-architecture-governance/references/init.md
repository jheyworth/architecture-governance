# Step 1: Initialize / Continue

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- Read the whole file before acting. Facilitator, not generator.
- No time estimates.

## TASK
1. Resolve `{workflow.default_catalog}` and `{workflow.default_profiles_dir}`. If the catalog is missing, stop and tell the user where to place it.
2. Scan `{planning_artifacts}` for an existing `architecture-governance.md`.
   - If present with `status: complete` → offer to (R)egenerate, (V)iew, or re-(B)ind only.
   - If present and partial → resume at `lastStep`.
   - If absent → create it with frontmatter:
     ```yaml
     ---
     workflowType: 'architecture-governance'
     stepsCompleted: [1]
     status: 'in-progress'
     ---
     ```
3. List the profiles found in the profiles dir (id + title), then load `references/select-profile.md`.