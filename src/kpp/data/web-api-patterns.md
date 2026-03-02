# Dataverse Web API Patterns

## Token Management

### Set Token Once Per Session

```powershell
# Set ONCE at start of session (valid ~1 hour)
$env:DATAVERSE_TOKEN = (az account get-access-token --resource https://{org}.crm.dynamics.com/ --query accessToken -o tsv)
```

### Refresh Only on 401 Error

```powershell
# Only refresh when getting 401 Unauthorized
if ($response.StatusCode -eq 401) {
    $env:DATAVERSE_TOKEN = (az account get-access-token --resource https://{org}.crm.dynamics.com/ --query accessToken -o tsv)
    # Retry the request
}
```

**DO NOT** acquire token on every API call. Token is valid for ~1 hour. Excessive requests trigger rate limits.

## Create Record

```bash
curl -X POST "https://{org}.crm.dynamics.com/api/data/v9.2/{entity_set}" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -H "Prefer: return=representation" \
  -d '{"vit_name": "Record Name", "vit_field": "value"}'
```

## Create with Relationship

```bash
curl -X POST "https://{org}.crm.dynamics.com/api/data/v9.2/{child_entity_set}" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"vit_name": "Child Name", "vit_parent@odata.bind": "/{parent_entity_set}(guid)"}'
```

## Query Records

```bash
# Simple query
curl "https://{org}.crm.dynamics.com/api/data/v9.2/{entity_set}?\$select=field1,field2" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"

# With filter
curl "https://{org}.crm.dynamics.com/api/data/v9.2/{entity_set}?\$filter=vit_field eq 'value'" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"

# With expand (relationships)
curl "https://{org}.crm.dynamics.com/api/data/v9.2/{entity_set}(guid)?\$expand=relationship_name" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

## 10-Attempt Workflow

When implementing changes and encountering blockers:

| Attempts | Strategy | Examples |
|----------|----------|----------|
| **1-3** | Standard approaches | Official docs, existing patterns, known APIs |
| **4-6** | Creative alternatives | Different APIs, workarounds, alternative endpoints |
| **7-9** | Combination strategies | Hybrid approaches, multi-step solutions |
| **10** | Ask for manual help | Document what was tried, request user intervention |

### After Manual Intervention

1. **Document** the manual steps taken
2. **Capture** the successful approach
3. **Update** relevant documentation
4. **Create automation** for future use if applicable

### When to Skip Attempts

Skip straight to asking user if:
- **Credentials required** that aren't available
- **UI-only action** with no API equivalent
- **External system** access needed
- **Destructive action** that needs confirmation

## Microsoft Docs First Rule

1. **LOCAL FIRST** — Check existing learnings in project docs
2. **MCP SECOND** — Query Microsoft Learning MCP for official documentation
3. **ASK USER** — After 6-7 repeated failures, request manual intervention

**NO HALLUCINATION:** Never guess API endpoints, parameters, or configurations. Verify against official documentation.
