<!-- TEMPLATE rendered by step-04. {{...}} are fill points. Append-only build. -->
---
workflowType: 'architecture-governance'
status: 'complete'
profile: '{{profile.id}}'
catalogVersion: '{{catalog_version}}'    # staleness pin
boundTo: 'bmad-create-architecture'
generatedAt: '{{current_date}}'
stepsCompleted: [1,2,3,4,5,6]
---

# Architecture Governance Contract — {{profile.title}}

> **This contract STEERS the architecture workflow.** The architect carries it as
> persistent context on every step. Clauses marked **MUST** are hard constraints;
> a conformance check runs against the produced `architecture.md` at completion.
> **Steering ≠ enforcement** — adherence is verified by the bound conformance check, not assumed.

## Scope & Provenance

- **Scenario / use case:** {{context.use_case}}
- **Jurisdictions:** {{context.jurisdictions}}
- **Default criticality:** {{context.default_criticality}}
- **AI in scope:** {{context.ai_in_scope}}
- **Frameworks:** {{frameworks}}  <!-- e.g. FCA Consumer Duty, PRA SS1/23, DORA, UK GDPR, EU AI Act -->
- **Derived from catalog version:** {{catalog_version}} (regenerate this contract if the catalog advances past this pin)

## Standing Facts (carried by the architect)

{{#each persistent_facts}}
- {{this}}
{{/each}}

## Clauses

{{#each clause_domains}}
### {{domain_title}}

{{#each clauses}}
#### {{id}} — {{title}}  `{{severity_badge}}`

> {{statement}}

- **Source:** {{source.framework}} — {{source.ref}}{{#if source.version}} ({{source.version}}){{/if}}
- **arc42 section:** §{{arc42_section}}
{{#if derived_from}}- **Traces to:** {{#each derived_from}}{{artifact}} / {{field}}{{/each}}{{/if}}
{{#if enforcement}}- **Enforcement:** {{enforcement.kind}}{{#if enforcement.check_ref}} → `{{enforcement.check_ref}}`{{/if}}{{#if enforcement.blocks_merge}} (blocks merge){{/if}}{{#if enforcement.evidence}} — evidence: {{enforcement.evidence}}{{/if}}{{/if}}
{{#if oscal_control}}- **OSCAL:** {{oscal_control}}{{/if}}

{{/each}}
{{/each}}

## Traceability Matrix

| Clause | Severity | arc42 § | Source | Traces to | Enforced by |
|--------|----------|---------|--------|-----------|-------------|
{{#each all_clauses}}| {{id}} | {{severity}} | §{{arc42_section}} | {{source.framework}} {{source.ref}} | {{derived_from_short}} | {{enforcement.kind}} |
{{/each}}

## Adherence

- **At design time:** this contract is registered in `bmad-create-architecture`'s `persistent_facts`; the architect acknowledges it on activation (pre-flight step).
- **At completion:** `check_governance_conformance.py` audits `architecture.md` against MUST clauses; violations are reported and (for `blocks_merge` clauses in CI) fail the build.
- **Staleness:** if any `derived_from` source artifact is newer than `generatedAt`, regenerate before relying on this contract.
