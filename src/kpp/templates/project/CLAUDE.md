# CLAUDE.md — {{PROJECT_NAME}}

## Project Overview

{{PROJECT_DESCRIPTION}}

This solution targets a **Dataverse / Power Platform** environment. All API calls
use the Dataverse Web API (OData v4). Use PAC CLI for solution lifecycle operations.

---

## Environment

| Variable | Value |
|----------|-------|
| Dataverse URL | `{{DATAVERSE_URL}}` |
| Publisher prefix | `{{PUBLISHER_PREFIX}}` |
| Solution name | `{{SOLUTION_NAME}}` |
| Tenant ID | `{{TENANT_ID}}` |

Set these in a local `.env` file (copy from `templates/dataverse/.env.template`).
Never commit secrets.

---

## Development Commands

```bash
# Authenticate to the target environment
pac auth create --environment {{DATAVERSE_URL}}

# Export the solution (unmanaged) after making changes in the maker portal
pac solution export \
  --path out/{{SOLUTION_NAME}}.zip \
  --name {{SOLUTION_NAME}} \
  --managed false

# Unpack for source control
pac solution unpack \
  --zipfile out/{{SOLUTION_NAME}}.zip \
  --folder src/{{SOLUTION_NAME}}

# Pack for deployment
pac solution pack \
  --zipfile out/{{SOLUTION_NAME}}.zip \
  --folder src/{{SOLUTION_NAME}}

# Import to target environment
pac solution import \
  --path out/{{SOLUTION_NAME}}.zip \
  --publish-changes \
  --force-overwrite

# Acquire a Dataverse token (device-code flow)
python templates/dataverse/auth.py \
  --tenant-id {{TENANT_ID}} \
  --dataverse-url {{DATAVERSE_URL}}
```

---

## Key Rules

### Token Management
- Tokens expire; always acquire a fresh token at the start of each session.
- For automation use service-principal flow (`--client-id` / `--client-secret`).
- The 10-attempt rule: retry token-dependent calls up to 10 times on transient
  401/429 errors before escalating.

### Entity Set Names
- Do **not** pluralise custom entity set names with the standard OData convention
  when the publisher prefix is involved — verify the actual `EntitySetName`
  value via `GET /api/data/v9.2/EntityDefinitions?$filter=LogicalName eq '...'`.
- Example: `{{PUBLISHER_PREFIX}}_myentity` → check actual set name before calling.

### Choice Fields (OptionSets)
- Use the integer value, not the label, when writing choice field values.
- Read label mappings from `GlobalOptionSetDefinitions` or `EntityDefinitions`.

### Lookups (`@odata.bind`)
- Use `@odata.bind` syntax for lookup fields on create/update:
  ```json
  { "ownerid@odata.bind": "/systemusers({{USER_GUID}})" }
  ```
- Do not pass the lookup GUID directly to a `_xxx_value` field on write.

### Microsoft Docs First
- Before using any Dataverse Web API feature, search the official docs:
  `https://learn.microsoft.com/power-apps/developer/data-platform/webapi/`
- Prefer the SDK/API reference over community posts or LLM memory.

---

## Architecture Notes

{{ARCHITECTURE_NOTES}}

---

## Related Files

- `templates/dataverse/auth.py` — token acquisition
- `templates/dataverse/mcp_proxy.py` — MCP stdio proxy
- `templates/dataverse/enable-mcp-client.py` — allowlist MCP client
- `templates/cicd/deploy.yml` — GitHub Actions deployment workflow
