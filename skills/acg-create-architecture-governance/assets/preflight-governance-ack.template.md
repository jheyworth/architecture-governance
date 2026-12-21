# Pre-Flight: Acknowledge Architecture Governance Contract

Before starting architecture design:

1. Read `{planning_artifacts}/architecture-governance.md` (and note its `profile`, `catalogVersion`, and `generatedAt` pin).
2. List every **MUST** clause id and title from the contract, together with its declared enforcement runtime (if any).
3. Remind the user that loading the contract is steering only; hard enforcement runs via `check_governance_conformance.py` on workflow completion.
4. Ask the user to explicitly acknowledge the MUST clauses (or note any clause they intend to waive via `{project-root}/_bmad/custom/governance-exemptions.json` with a reason, approver, and expiry date) before proceeding to Step 1.
