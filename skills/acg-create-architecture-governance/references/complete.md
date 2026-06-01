# Step 6: Completion & Handoff

> Communicate in `{communication_language}`; write outputs in `{document_output_language}`.

## RULES
- Final step. Update frontmatter, then hand off.

## TASK
1. Update the contract frontmatter:
   ```yaml
   stepsCompleted: [1,2,3,4,5,6]
   status: 'complete'
   boundTo: 'bmad-create-architecture'
   catalogVersion: '<pin>'
   completedAt: '{{current_date}}'
   ```
2. Summarise: profile used, clause count by severity, frameworks, files written (contract + binding + stubs), and the staleness pin.
3. State the steer-vs-enforce split plainly: the architect will now carry the contract every step; the conformance check runs at architecture completion.
4. Next step: run `bmad-create-architecture`. Then invoke `bmad-help`.
5. Run `{workflow.on_complete}` if set.

## Progression

This is the terminal stage. When complete, hand off to bmad-create-architecture.
