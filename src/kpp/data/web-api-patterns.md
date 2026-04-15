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

## Multiple Token Resources

Different Power Platform APIs require different token resources:

```bash
# Dataverse Web API (CRUD, metadata, entity operations)
export DATAVERSE_TOKEN=$(az account get-access-token --resource https://{org}.crm.dynamics.com/ --query accessToken -o tsv)

# Power Apps Management API (app listing, details, source extraction)
PA_TOKEN=$(az account get-access-token --resource https://service.powerapps.com/ --query accessToken -o tsv)
```

| API | Token Resource | Use For |
|-----|---------------|---------|
| Dataverse Web API | `https://{org}.crm.dynamics.com/` | Record CRUD, entity metadata |
| Power Apps Management | `https://service.powerapps.com/` | App listing, source extraction |
| **WRONG** | `https://api.powerapps.com/` | Returns `InvalidAuthenticationAudience` |

## Power Apps Management API

### List Apps in Environment

```bash
curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps?api-version=2016-11-01&%24filter=environment%20eq%20%27{ENV_ID}%27" \
  -H "Authorization: Bearer $PA_TOKEN"
```

### Get App Details

```bash
curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps/{APP_ID}?api-version=2016-11-01" \
  -H "Authorization: Bearer $PA_TOKEN"
```

**Key response properties:**
- `properties.appUris.codeAppSourceUri.value` — Full source code ZIP (Code Apps)
- `properties.appUris.codeAppPackageUri.value` — Compiled build output
- `properties.databaseReferences` — Connected Dataverse tables
- `properties.appPlayUri` — Play URL

## Data Loading Patterns

### SQLite to Dataverse Pipeline

When loading data from external databases to Dataverse:

1. **Discover entity set names** — Query each entity individually (batch `startswith` not supported)
2. **Map text values to picklist integers** — Choice fields are integers, not strings
3. **Handle field type mismatches** — Integer vs decimal, string max length
4. **Idempotent loads** — Check for existing records before creating (query by unique key)
5. **Batch responsibly** — Dataverse has API rate limits; don't overwhelm with concurrent requests

### Example Loader Pattern (Node.js)

```javascript
async function loadRecords(entitySet, records, mapFn) {
  for (const record of records) {
    const payload = mapFn(record);
    // Check if exists
    const existing = await dvQuery(`${entitySet}?$filter=uniqueField eq '${record.key}'&$top=1`);
    if (existing.value.length === 0) {
      await dvCreate(entitySet, payload);
    }
  }
}
```

## Batch Operations

Use `$batch` to send multiple operations in a single HTTP round-trip, reducing latency for bulk creates or updates.

```bash
curl -X POST "https://{org}.crm.dynamics.com/api/data/v9.2/\$batch" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: multipart/mixed;boundary=batch_AAA" \
  -H "Accept: application/json" \
  -d $'--batch_AAA\r\nContent-Type: application/http\r\nContent-Transfer-Encoding: binary\r\n\r\nPOST /api/data/v9.2/vit_sdlcprojects HTTP/1.1\r\nContent-Type: application/json\r\n\r\n{"vit_name": "Project Alpha"}\r\n--batch_AAA\r\nContent-Type: application/http\r\nContent-Transfer-Encoding: binary\r\n\r\nPOST /api/data/v9.2/vit_sdlcprojects HTTP/1.1\r\nContent-Type: application/json\r\n\r\n{"vit_name": "Project Beta"}\r\n--batch_AAA--'
```

**Prefer Python SDK `CreateMultiple`** over manual batch requests when available — it handles chunking, retries, and error parsing automatically.

## Aggregation Queries ($apply)

`$apply` enables server-side aggregation. **Not supported by the Python SDK** — use direct Web API calls.

```bash
# Count records grouped by status
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcfindings?\$apply=groupby((vit_status),aggregate(%24count%20as%20count))" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"

# Sum a numeric field grouped by project
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcfindings?\$apply=groupby((vit_project),aggregate(vit_efforthours%20with%20sum%20as%20totaleffort))" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"

# Filter then aggregate (filter must come before apply)
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcfindings?\$apply=filter(vit_severity%20eq%20949930000)/groupby((vit_status),aggregate(%24count%20as%20count))" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

## Error Code Reference

| Error Code | Name | Cause | Recovery |
|------------|------|-------|----------|
| `0x80040216` | ObjectDoesNotExist | Record GUID not found | Verify GUID; check entity set name |
| `0x80048d19` | DuplicateDetectionTriggered | Duplicate detection rule matched | Query for existing record first; use upsert |
| `0x8004431a` | PicklistValueOutOfRange | Integer value not in OptionSet | Query OptionSet metadata to get valid values |
| `0x80040220` | PrivilegeNotHeld | User lacks required security role privilege | Check security roles; use service account with correct role |
| `0x80060891` | ThrottlingBurstLimitExceeded | Too many API calls in short window | Add delays between calls; use exponential backoff |
| `0x80060892` | ThrottlingTimeExceeded | Sustained high request rate | Reduce concurrency; batch operations |
| `0x80044350` | InvalidEntityName | Entity logical name not recognized | Check spelling; verify entity exists with EntityDefinitions API |
| `0x8005F103` | ConcurrencyVersionMismatch | ETag mismatch on conditional update | Re-fetch record to get current ETag; retry PATCH |
