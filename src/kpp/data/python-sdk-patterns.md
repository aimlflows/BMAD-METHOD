# PowerPlatform-Dataverse-Client Python SDK Patterns

Reference for using the `PowerPlatform-Dataverse-Client` Python SDK for Dataverse operations.

---

## Installation

```bash
pip install PowerPlatform-Dataverse-Client
# Optional but recommended
pip install azure-identity pandas
```

---

## Authentication

### Interactive (DeviceCodeCredential)

```python
from azure.identity import DeviceCodeCredential
from dataverse_client import DataverseClient

credential = DeviceCodeCredential(tenant_id="<tenant-id>", client_id="<client-id>")
client = DataverseClient(
    resource_url="https://<org>.crm.dynamics.com",
    credential=credential
)
```

### Service-to-Service (ClientSecretCredential)

```python
from azure.identity import ClientSecretCredential
from dataverse_client import DataverseClient

credential = ClientSecretCredential(
    tenant_id="<tenant-id>",
    client_id="<client-id>",
    client_secret="<client-secret>"
)
client = DataverseClient(
    resource_url="https://<org>.crm.dynamics.com",
    credential=credential
)
```

> **Rule:** Always use `ClientSecretCredential` in automated pipelines and containers. `DeviceCodeCredential` is for local developer sessions only.

---

## Single Record CRUD

### Create

```python
record = {
    "vit_name": "Phase 1",
    "vit_status": 949930000,                           # Choice = integer
    "vit_sdlcprojectid@odata.bind": "/vit_sdlcprojects(00000000-0000-0000-0000-000000000001)"
}
created_id = client.create("vit_sdlcphases", record)
print(f"Created: {created_id}")
```

### Get (Single Record)

```python
record = client.get(
    "vit_sdlcphases",
    "00000000-0000-0000-0000-000000000001",
    select=["vit_name", "vit_status", "createdon"]
)
print(record["vit_name"])
```

### Update

```python
client.update(
    "vit_sdlcphases",
    "00000000-0000-0000-0000-000000000001",
    {"vit_status": 949930001, "vit_description": "Updated description"}
)
```

### Delete

```python
client.delete("vit_sdlcphases", "00000000-0000-0000-0000-000000000001")
```

---

## OData Queries

### $select — Restrict Columns

```python
results = client.query(
    "vit_sdlcprojects",
    select=["vit_name", "vit_projectcode", "statecode"]
)
for r in results:
    print(r["vit_name"])
```

### $filter — Condition Filtering

```python
results = client.query(
    "vit_sdlcprojects",
    select=["vit_name", "vit_status"],
    filter="vit_status eq 949930000 and statecode eq 0"
)
```

### $orderby — Sorting

```python
results = client.query(
    "vit_sdlcphases",
    select=["vit_name", "createdon"],
    orderby="createdon desc"
)
```

### $top — Limit Results

```python
results = client.query(
    "vit_sdlcprojects",
    select=["vit_name"],
    top=50
)
```

### $expand — Related Records (1:N and N:1 Only)

```python
# Expand N:1 parent lookup
results = client.query(
    "vit_sdlcphases",
    select=["vit_name", "vit_status"],
    expand="vit_sdlcprojectid($select=vit_name,vit_projectcode)"
)
```

> **WARNING:** `$expand` for N:N relationships is **not supported** by the Python SDK — use the Web API directly for N:N navigation property expansion.

---

## Bulk Operations

**Always prefer bulk operations over individual calls in loops.**

### CreateMultiple

```python
records = [
    {"vit_name": f"Phase {i}", "vit_sequence": i}
    for i in range(1, 51)
]
ids = client.create_multiple("vit_sdlcphases", records)
print(f"Created {len(ids)} records")
```

### UpdateMultiple

```python
updates = [
    {"vit_sdlcphaseid": "guid-1", "vit_status": 949930001},
    {"vit_sdlcphaseid": "guid-2", "vit_status": 949930002},
]
client.update_multiple("vit_sdlcphases", updates)
```

### Upsert (Create or Update)

```python
# Uses alternate key — entity must have alternate key defined
client.upsert(
    "vit_sdlcprojects",
    alternate_key={"vit_projectcode": "PROJ-001"},
    data={"vit_name": "SDLC Project Alpha", "vit_status": 949930000}
)
```

> **Performance rule:** Bulk operations batch requests internally. A loop of 1 000 `client.create()` calls is ~10× slower than one `client.create_multiple()` call.

---

## CSV Import Pattern

```python
import csv
from dataverse_client import DataverseClient

def import_projects_from_csv(client: DataverseClient, csv_path: str) -> None:
    STATUS_MAP = {"Active": 949930000, "Inactive": 949930001, "Draft": 949930002}
    batch: list[dict] = []

    with open(csv_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            record = {
                "vit_name": row["Project Name"].strip(),
                "vit_projectcode": row["Code"].strip(),
                "vit_status": STATUS_MAP.get(row["Status"], 949930000),
            }
            if row.get("Owner GUID"):
                record["ownerid@odata.bind"] = f"/systemusers({row['Owner GUID'].strip()})"
            batch.append(record)

            if len(batch) >= 100:          # flush every 100 rows
                client.create_multiple("vit_sdlcprojects", batch)
                batch.clear()

    if batch:
        client.create_multiple("vit_sdlcprojects", batch)

    print("Import complete")
```

---

## Lookup Binding (`@odata.bind`)

Lookup fields must use the `@odata.bind` annotation on **create** and **update**.

### Rules

1. The key format is `<field_logical_name>@odata.bind`
2. The value must start with a **leading slash**: `/entity_set_name(guid)`
3. Use the **entity set name** (plural), not the logical name — but note the convention: Dataverse auto-pluralises most names; verify via metadata if uncertain.
4. Never quote the GUID in braces — correct: `(abc123...)`, wrong: `("abc123...")`

```python
# Correct
record = {
    "vit_name": "Phase 2",
    "vit_sdlcprojectid@odata.bind": "/vit_sdlcprojects(00000000-0000-0000-0000-000000000001)",
    "ownerid@odata.bind": "/systemusers(00000000-0000-0000-0000-000000000002)"
}
client.create("vit_sdlcphases", record)

# WRONG — will cause 400 error
# "vit_sdlcprojectid": "00000000-0000-0000-0000-000000000001"
```

---

## `$select` with Lookup Columns

To retrieve a lookup field's GUID and display name, use the `_<field>_value` convention:

```python
results = client.query(
    "vit_sdlcphases",
    select=[
        "vit_name",
        "_vit_sdlcprojectid_value",          # GUID of the related project
        "_ownerid_value"                      # GUID of the owner
    ]
)
for r in results:
    project_id = r["_vit_sdlcprojectid_value"]
    project_name = r.get("_vit_sdlcprojectid_value@OData.Community.Display.V1.FormattedValue")
```

---

## Field Name Casing Rules

| Field Category | Convention | Example |
|---|---|---|
| Structural / schema attributes | lowercase with underscores | `vit_name`, `statecode`, `createdon` |
| Navigation properties (expand) | mixed case, camelCase PascalCase | `vit_sdlcprojectid_vit_sdlcphases` |
| Lookup `_value` suffix fields | lowercase with underscores + `_value` | `_vit_sdlcprojectid_value` |
| System / audit fields | lowercase | `createdon`, `modifiedon`, `createdby` |
| OData annotations | dot-separated namespaced | `@OData.Community.Display.V1.FormattedValue` |

---

## Aggregation

The Python SDK does **not** support `$apply` (OData aggregation). Use one of:

### Option 1 — Web API directly (simple counts/sums)

```python
import requests

url = "https://<org>.crm.dynamics.com/api/data/v9.2/vit_sdlcphases"
params = {
    "$apply": "groupby((vit_status),aggregate($count as count))"
}
headers = {"Authorization": f"Bearer {token}", "OData-Version": "4.0"}
resp = requests.get(url, params=params, headers=headers)
data = resp.json()["value"]
```

### Option 2 — pandas for complex analytics

```python
import pandas as pd

all_phases = client.query("vit_sdlcphases", select=["vit_status", "vit_name"])
df = pd.DataFrame(all_phases)
summary = df.groupby("vit_status")["vit_name"].count()
print(summary)
```

---

## Error Handling

```python
from dataverse_client.exceptions import HttpError

def safe_create(client: DataverseClient, entity: str, data: dict) -> str | None:
    try:
        return client.create(entity, data)
    except HttpError as e:
        if e.status_code == 401:
            # Token expired — re-authenticate and retry once
            client.refresh_token()
            return client.create(entity, data)
        elif e.status_code == 412:
            # Precondition failed — likely optimistic concurrency mismatch
            print(f"Concurrency conflict on {entity}: {e.message}")
            return None
        elif e.status_code == 429:
            # Rate limited — back off and retry
            import time
            retry_after = int(e.headers.get("Retry-After", 60))
            print(f"Rate limited. Waiting {retry_after}s...")
            time.sleep(retry_after)
            return client.create(entity, data)
        else:
            raise
```

### Common HTTP Status Codes

| Code | Meaning | Action |
|---|---|---|
| 401 | Token expired or invalid | Re-authenticate, retry once |
| 400 | Bad request (bad field name, wrong type) | Fix payload — do not retry |
| 403 | Insufficient privileges | Check security role assignment |
| 404 | Record not found | Verify GUID, check entity set name |
| 412 | Precondition failed (optimistic concurrency) | Re-fetch record, merge, retry |
| 429 | Rate limited | Honour `Retry-After` header |
| 500 | Server error | Log and escalate; do not loop-retry |
