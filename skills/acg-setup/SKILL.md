---
name: acg-setup
description: Sets up the Architecture Governance module in a project. Use when the user requests to 'install architecture governance module', 'configure Architecture Governance', or 'setup Architecture Governance'.
---

# Module Setup

## Overview

Installs and configures the Architecture Governance module into a project. Module identity (name, code `acg`, version) comes from `assets/module.yaml`. Collects user preferences and writes them to three files:

- `{project-root}/_bmad/config.yaml` — shared project config: core settings at root (e.g. `output_folder`, `document_output_language`) plus an `acg` section with module metadata and module-specific values. User-only keys (`user_name`, `communication_language`) are never written here.
- `{project-root}/_bmad/config.user.yaml` — personal settings intended to be gitignored: `user_name`, `communication_language`, and any module variable marked `user_setting: true` in `assets/module.yaml`.
- `{project-root}/_bmad/module-help.csv` — registers the module's capabilities for the help system.

Both config scripts use an anti-zombie pattern: existing entries for this module are removed before writing fresh ones, so stale values never persist. `{project-root}` is a literal token in config values — never substitute it with an actual path; it signals the value is relative to the project root.

## On Activation

1. Read `assets/module.yaml` for module metadata and variable definitions (the `code` field, `acg`, is the module identifier).
2. Check whether `{project-root}/_bmad/config.yaml` exists. If a section matching `acg` is already present, inform the user this is an update.
3. If the user provides arguments (e.g. `accept all defaults`, `--headless`, or inline values), map provided values to config keys, use defaults for the rest, and skip interactive prompting. Always display the full confirmation summary at the end.

## Collect Configuration

Ask the user for values, showing defaults in brackets, and present them together so the user can respond once with only what they want to change. Never tell the user to "press enter" or "leave blank" — in a chat interface they must type something.

Default priority (highest wins): existing config values, then `assets/module.yaml` defaults.

- Core config (only if no core keys exist yet): `user_name` (default: BMad), `communication_language` and `document_output_language` (default: English — one language question, both keys get the answer), `output_folder` (default: `{project-root}/_bmad-output`). Of these, `user_name` and `communication_language` are written exclusively to `config.user.yaml`.
- Module config: read each variable in `assets/module.yaml` that has a `prompt` field (`governance_output_folder`, `enforcement_runtime`) and ask using that prompt with its default.

## Write Configuration

1. Write a JSON answers file using the nested `core` and `module` shape expected by `merge-config.py` (a flat JSON silently skips module variables):

   ```json
   {
     "core": {
       "user_name": "Alex",
       "communication_language": "English",
       "document_output_language": "English",
       "output_folder": "{project-root}/_bmad-output"
     },
     "module": {
       "governance_output_folder": "{project-root}/_bmad-output/governance",
       "enforcement_runtime": "none"
     }
   }
   ```

2. Merge config:
   `python3 scripts/merge-config.py --config-path {project-root}/_bmad/config.yaml --user-config-path {project-root}/_bmad/config.user.yaml --module-yaml assets/module.yaml --answers {answers-file}`
3. Merge help entries:
   `python3 scripts/merge-help-csv.py --source assets/module-help.csv --target {project-root}/_bmad/module-help.csv`
4. Present a confirmation summary of every value written and the files touched, then show the module greeting from `assets/module.yaml`.

## Next Step

Once configured, run `acg-create-architecture-governance` to produce a governance contract and bind it to the architecture workflow. At activation it reads config in order: `{project-root}/_bmad/config.yaml`, then `{project-root}/_bmad/config.user.yaml`, then `{project-root}/_bmad/bmm/config.yaml` only if present (falling back to `{project-root}/_bmad-output/planning-artifacts` for `planning_artifacts`).
