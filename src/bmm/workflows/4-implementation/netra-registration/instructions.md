# NETRA Self-Registration Migration Instructions

<critical>The workflow execution engine is governed by: {project-root}/_bmad/core/tasks/workflow.xml</critical>
<critical>You MUST have already loaded and processed: {project-root}/_bmad/bmm/workflows/4-implementation/netra-registration/workflow.yaml</critical>
<critical>Communicate all responses in {communication_language}</critical>
<critical>Migration steps that mutate opal.yaml or Archon state MUST pass through a proposed → HITL-approved gate. Never apply silently.</critical>
<critical>Tier-aware per ADR-0023: the audit response carries a `role` field. `role: independent` uses the 6-invariant sprint-container path (netra/tui/terminalpref). `role: governed` uses the composition path (Kyros/opal/Archon/bmad/PI/SDLCSec — no own archon_projects row; work rolls into netra via netra.governance.governs_projects).</critical>

<workflow>

<step n="1" goal="Resolve project + fetch current state (kio-orchestrator)">
  <action>Load ADR-0022 (netra/docs/adr/0022-uniform-dev-work-standard-across-registered-projects.md) into context.</action>
  <action>Call MCP tool `netra_list_known_projects` — confirm {project_id} is in the list. If not, error out with "unknown project — add to opal.yaml first".</action>
  <action>Dispatch to kio-analyst with the project id + audit context.</action>
</step>

<step n="2" goal="Run the tier-aware audit (kio-analyst)">
  <action>Call MCP tool `netra_audit_project({project_id})`.</action>
  <action>Parse the response: `role`, `compliance`, `invariants`, `gaps`, `recommended_next_action`.</action>
  <action>If `compliance == "OK"` (independent) or `compliance == "Governed"` (governed sub-project), jump to step 6 (nothing to migrate — persist the verdict).</action>
  <action>Store the raw audit result to workflow_run.outputs.audit_report.</action>
</step>

<step n="3" goal="Draft migration plan (kio-architect)">
  <action>BRANCH ON ROLE (per ADR-0023):

  IF `role == "independent"` (netra/tui/terminalpref + future own-cadence projects):
  For each gap in the audit:
    - `archon_project_row` missing → propose `POST /api/projects` payload
    - `opal_yaml_registered` missing → propose `opal.yaml` patch: new project entry with role/type/tags/owned_flux_kustomizations skeleton
    - `governance.dev_work` missing → propose `opal.yaml` patch: dev_work: block copied from netra's + templated
    - `governance.knowledge` missing → mark "await Slice 7", no action here
    - `legacy_backlog_files` present → propose grandfathering line in ADR-0022, NOT deletion
    - `kio_runner_reachable` missing → propose creating a starter kio-analyst task ("audit this project's readiness")

  IF `role == "governed"` (Kyros/opal/Archon/bmad/PI/SDLCSec + future sub-projects):
  For each gap in the audit:
    - `opal_yaml_registered` missing → propose `opal.yaml` patch: new project entry with role/type/tags
    - `governs_projects_member` missing → propose `opal.yaml` patch adding this project to `netra.governance.governs_projects` with `artifact` + `kustomizations`. Do NOT propose creating an archon_projects row for this project — that would violate ADR-0023.
    - `work_tracked_under_netra` NEUTRAL (ok=null) → NO ACTION. Silence is fine for a stable governed sub-project; only propose a starter task under netra (`feature=<name>`) if Kris explicitly asks for one during HITL.
  </action>
  <action>Each proposal is a DIFF (git-style) or a JSON payload. Never raw prose.</action>
  <action>Store migration_plan to workflow_run.outputs.migration_plan.</action>
</step>

<step n="4" goal="HITL gate (kio-sm)">
  <action>Post workflow_run status → `review`. Emit AG-UI Interrupt with reason `netra-registration-migration-plan-approval`.</action>
  <action>Wait for {user_name} to approve/reject/redirect via the Archon Review Gate panel.</action>
  <action>If rejected: mark run as failed, exit. If redirected: capture new scope + re-run from step 3.</action>
</step>

<step n="5" goal="Apply migrations (kio-dev) — gated by scope=audit-and-remediate">
  <action>If {scope} != 'audit-and-remediate', skip execution. Set migrations_applied = []. Go to step 6.</action>
  <action>For each approved proposal in migration_plan:
    - Archon POST → call kyros-api directly
    - opal.yaml patch → REQUIRES Slice 4c git-fs to write; log as "deferred: needs git-fs"
    - File moves → REQUIRES git-fs; log as "deferred"
  </action>
  <action>Log every applied change to workflow_run.outputs.migrations_applied with before/after diff.</action>
</step>

<step n="6" goal="Verify (kio-qa)">
  <action>Re-run `netra_audit_project({project_id})`.</action>
  <action>Store as workflow_run.outputs.verify_report.</action>
  <action>Compare with the pre-migration audit: emit a summary of `compliance` transitions per invariant.</action>
</step>

<step n="7" goal="Summarize + close (kio-sm)">
  <output>
  ## Registration audit — {project_id}

  **Before:** {{compliance_before}} · **After:** {{compliance_after}}

  ### Invariants
  {{invariants_table_after}}

  ### Migrations applied ({{n}})
  {{migrations_summary}}

  ### Deferred
  {{deferred_list}} — most require Slice 4c (git-fs) or Slice 7 (KB config) to fully close.

  ### Recommended next
  {{recommended_next_action}}
  </output>
  <action>POST /api/workflow-runs/{run_id}/complete with the outputs bundle above.</action>
  <action>Emit AG-UI RunFinished. Also POST `/outcomes` with verdict = "migrated" or "audited-only".</action>
</step>

</workflow>
