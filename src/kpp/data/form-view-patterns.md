# Form and View Patterns — FormXml & FetchXml/LayoutXml

Reference for creating and modifying Dataverse forms and views via the Web API.

---

## FormXml Structure

Forms are stored as XML in the `formxml` field of the `systemforms` entity. Below is the minimal structure for a Main form.

```xml
<form>
  <tabs>
    <tab name="tab_general" id="{GENERATE-GUID}" expanded="true">
      <labels>
        <label description="General" languagecode="1033" />
      </labels>
      <columns>
        <column width="100%">
          <sections>
            <section name="section_main" id="{GENERATE-GUID}" showlabel="false">
              <labels>
                <label description="General" languagecode="1033" />
              </labels>
              <rows>
                <row>
                  <cell id="{GENERATE-GUID}">
                    <labels>
                      <label description="Name" languagecode="1033" />
                    </labels>
                    <control id="vit_name" classid="{4273EDBD-AC1D-40d3-9FB2-095C621B552D}" datafieldname="vit_name" disabled="false" />
                  </cell>
                </row>
                <row>
                  <cell id="{GENERATE-GUID}">
                    <labels>
                      <label description="Status" languagecode="1033" />
                    </labels>
                    <control id="vit_status" classid="{3EF39988-22BB-4f0b-BBBE-64B5A3748AEE}" datafieldname="vit_status" disabled="false" />
                  </cell>
                </row>
              </rows>
            </section>
          </sections>
        </column>
      </columns>
    </tab>
  </tabs>
</form>
```

### Key Rules
- Every `tab`, `section`, and `cell` must have a unique GUID in `id` (generate with `uuid.uuid4()`).
- `classid` determines the control type — see the table below.
- `datafieldname` must match the field's **logical name** exactly (lowercase).
- `disabled="false"` makes the field editable; use `disabled="true"` for read-only.

---

## Form Control ClassIDs

| Field Type | ClassID (GUID) |
|---|---|
| Text (single line) | `{4273EDBD-AC1D-40d3-9FB2-095C621B552D}` |
| Multi-line Text | `{E0DECE4B-6FC8-4a8f-A065-082708572369}` |
| Whole Number | `{C6D124CA-7EDA-4a60-AEA9-7FB8478354FF}` |
| Decimal Number | `{5D68B988-0661-4db2-BC3E-17598AD3BE6C}` |
| Currency | `{533B9E00-756B-4312-95A0-DC888637AC78}` |
| Date and Time | `{5B773807-9FB2-42db-97C3-7A91EFF8ADFF}` |
| Lookup | `{270BD3DB-D9AF-4782-9025-509E298DEC0A}` |
| Choice (Option Set) | `{3EF39988-22BB-4f0b-BBBE-64B5A3748AEE}` |
| Boolean (Two Options) | `{67FAC785-CD58-4f9f-ABB3-4B7DDC6ED5ED}` |
| Image | `{B9A4FE11-8CCD-4a96-877A-D9D56D66D7AF}` |
| File | `{ADA2203E-B4CD-49BE-AE35-D5B87B543FCE}` |
| Regarding (polymorphic lookup) | `{270BD3DB-D9AF-4782-9025-509E298DEC0A}` |

---

## Creating a Form via Web API

### POST to `systemforms`

```bash
curl -s -X POST \
  "https://{org}/api/data/v9.2/systemforms" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -H "OData-MaxVersion: 4.0" \
  -H "OData-Version: 4.0" \
  -d '{
    "name": "Main Form",
    "objecttypecode": "vit_sdlcproject",
    "type": 2,
    "formxml": "<form><tabs>...</tabs></form>"
  }'
```

### Form `type` Values

| Value | Form Type |
|---|---|
| 2 | Main |
| 6 | Quick Create |
| 7 | Quick View |
| 11 | Card |

### Python Helper (generate and POST a form)

```python
import uuid
import json
import requests

def create_main_form(token: str, org_url: str, entity_name: str, fields: list[dict]) -> str:
    """
    fields: [{"logical_name": "vit_name", "label": "Name", "classid": "{4273...}"}]
    Returns the new form's systemformid.
    """
    rows_xml = ""
    for f in fields:
        cell_id = str(uuid.uuid4())
        rows_xml += f"""
        <row>
          <cell id="{{{cell_id}}}">
            <labels><label description="{f['label']}" languagecode="1033" /></labels>
            <control id="{f['logical_name']}" classid="{f['classid']}"
                     datafieldname="{f['logical_name']}" disabled="false" />
          </cell>
        </row>"""

    tab_id = str(uuid.uuid4())
    section_id = str(uuid.uuid4())
    formxml = f"""<form><tabs>
      <tab name="tab_general" id="{{{tab_id}}}" expanded="true">
        <labels><label description="General" languagecode="1033" /></labels>
        <columns><column width="100%"><sections>
          <section name="section_main" id="{{{section_id}}}" showlabel="false">
            <labels><label description="General" languagecode="1033" /></labels>
            <rows>{rows_xml}</rows>
          </section>
        </sections></column></columns>
      </tab>
    </tabs></form>"""

    payload = {
        "name": "Main Form",
        "objecttypecode": entity_name,
        "type": 2,
        "formxml": formxml
    }
    resp = requests.post(
        f"{org_url}/api/data/v9.2/systemforms",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "OData-MaxVersion": "4.0",
            "OData-Version": "4.0",
            "Prefer": "return=representation"
        },
        json=payload,
        timeout=30
    )
    resp.raise_for_status()
    return resp.json()["systemformid"]
```

---

## Publishing After Changes

After creating or updating forms, views, or any metadata, you **must publish** before changes are visible.

### Publish Specific Components

```bash
curl -s -X POST \
  "https://{org}/api/data/v9.2/PublishXml" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "ParameterXml": "<importexportxml><entities><entity>vit_sdlcproject</entity></entities></importexportxml>"
  }'
```

### Publish Everything (use sparingly — slow)

```bash
curl -s -X POST \
  "https://{org}/api/data/v9.2/PublishAllXml" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{}'
```

> **Performance:** Batch all metadata changes first, then call `PublishXml` once. Each publish call is expensive (5–30 seconds).

---

## FetchXml Query Definition

FetchXml is the query language used in Dataverse views (and also accepted by the Web API via `?fetchXml=`).

```xml
<fetch version="1.0" output-format="xml-platform" mapping="logical" distinct="false" count="50">
  <entity name="vit_sdlcproject">
    <attribute name="vit_name" />
    <attribute name="vit_projectcode" />
    <attribute name="vit_status" />
    <attribute name="createdon" />
    <filter type="and">
      <condition attribute="statecode" operator="eq" value="0" />
    </filter>
    <order attribute="createdon" descending="true" />
  </entity>
</fetch>
```

### FetchXml Key Attributes

| Attribute | Purpose |
|---|---|
| `count` | Max records to return (like `$top`) |
| `distinct` | Remove duplicates (`true`/`false`) |
| `aggregate` | Enable aggregation mode (`true`/`false`) |
| `page` / `count` | Paging (use with `paging-cookie`) |

---

## LayoutXml Column Definition

LayoutXml defines which columns appear in the grid view and their widths.

```xml
<grid name="resultset" object="10050" jump="vit_name" select="1" icon="1" preview="1">
  <row name="result" id="vit_sdlcprojectid">
    <cell name="vit_name"         width="300" />
    <cell name="vit_projectcode"  width="150" />
    <cell name="vit_status"       width="150" />
    <cell name="createdon"        width="150" />
  </row>
</grid>
```

### Key Attributes

| Attribute | Purpose |
|---|---|
| `object` | Entity type code (integer) — find via metadata query |
| `jump` | Column used for the record link (usually the primary name field) |
| `id` (on `<row>`) | Primary key field logical name |
| `width` | Column pixel width |

---

## Creating a View via Web API

Views are stored in `savedqueries`. A Public view has `querytype = 0`.

```bash
curl -s -X POST \
  "https://{org}/api/data/v9.2/savedqueries" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -H "OData-MaxVersion: 4.0" \
  -H "OData-Version: 4.0" \
  -d '{
    "name": "Active SDLC Projects",
    "returnedtypecode": "vit_sdlcproject",
    "querytype": 0,
    "fetchxml": "<fetch version=\"1.0\" ...>...</fetch>",
    "layoutxml": "<grid name=\"resultset\" ...>...</grid>",
    "description": "All active SDLC projects ordered by creation date"
  }'
```

### `querytype` Values

| Value | View Type |
|---|---|
| 0 | Public View |
| 1 | Advanced Find |
| 2 | Associated View |
| 4 | Quick Find |
| 64 | Lookup View |

---

## Modifying Existing Views

### 1. GET the existing view

```bash
curl -s \
  "https://{org}/api/data/v9.2/savedqueries?\$filter=name eq 'Active SDLC Projects'&\$select=savedqueryid,fetchxml,layoutxml" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "OData-MaxVersion: 4.0"
```

### 2. Modify and PATCH

```bash
curl -s -X PATCH \
  "https://{org}/api/data/v9.2/savedqueries({savedqueryid})" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -H "OData-MaxVersion: 4.0" \
  -d '{
    "fetchxml": "<fetch version=\"1.0\" ...>...</fetch>",
    "layoutxml": "<grid name=\"resultset\" ...>...</grid>"
  }'
```

### 3. Publish the entity

```bash
curl -s -X POST \
  "https://{org}/api/data/v9.2/PublishXml" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "ParameterXml": "<importexportxml><entities><entity>vit_sdlcproject</entity></entities></importexportxml>"
  }'
```

---

## Metadata Propagation Delay Handling

After publishing customizations, there is a **1–5 second propagation delay** before changes are visible via the API or in the browser. Handle this in scripts with a retry pattern.

```python
import time
import requests

def wait_for_metadata(
    token: str,
    org_url: str,
    entity_name: str,
    field_name: str,
    max_attempts: int = 10,
    delay_seconds: float = 2.0
) -> bool:
    """Wait until a newly created field appears in entity metadata."""
    url = (
        f"{org_url}/api/data/v9.2/EntityDefinitions(LogicalName='{entity_name}')"
        f"/Attributes(LogicalName='{field_name}')"
    )
    headers = {
        "Authorization": f"Bearer {token}",
        "OData-MaxVersion": "4.0",
        "OData-Version": "4.0"
    }
    for attempt in range(1, max_attempts + 1):
        resp = requests.get(url, headers=headers, timeout=15)
        if resp.status_code == 200:
            return True
        print(f"Attempt {attempt}/{max_attempts}: metadata not yet available (HTTP {resp.status_code})")
        time.sleep(delay_seconds)
    return False

# Usage after publishing
if wait_for_metadata(token, org_url, "vit_sdlcproject", "vit_newfield"):
    print("Field is available — proceeding")
else:
    raise RuntimeError("Field did not appear after publish — check for errors")
```

> **Rule:** Never assume metadata is immediately available after a POST/PATCH to entity definitions or a `PublishXml` call. Always verify with a retry loop before dependent operations.
