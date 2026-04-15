# Dataverse Entity Conventions

## Naming Conventions

### Entity Names

| Component | Convention | Example |
|-----------|------------|---------|
| Logical Name | `{publisher_prefix}_` + lowercase | `vit_sdlcprojects` |
| Display Name | Title Case | `SDLC Projects` |
| Schema Name | `{publisher_prefix}_` + PascalCase | `vit_SDLCProjects` |
| Entity Set | Same as logical name | `vit_sdlcprojects` |

**Important:** Custom entity set names do NOT get pluralized.
- Correct: `vit_sdlcprojects`
- Wrong: `vit_sdlcprojectses`

### Field Names

| Component | Convention | Example |
|-----------|------------|---------|
| Logical Name | `{publisher_prefix}_` + lowercase | `vit_projectcode` |
| Display Name | Title Case | `Project Code` |
| Schema Name | `{publisher_prefix}_` + PascalCase | `vit_ProjectCode` |

## Relationships

### Creating Relationships via Web API

Use `@odata.bind` format:

```json
{
  "vit_name": "Build Phase",
  "vit_project@odata.bind": "/vit_sdlcprojects(00000000-0000-0000-0000-000000000000)"
}
```

### Relationship Types

| Type | Use Case | Cascade |
|------|----------|---------|
| 1:N | Parent-child (Project→Phases) | Delete: Cascade |
| N:N | Many-to-many (Findings↔Controls) | Delete: RemoveLink |
| N:1 | Lookup (Phase→Project) | Delete: Restrict |

## Choice Fields (OptionSets)

### Standard Prefix

All choice values use publisher-specific prefix. Different publishers use different prefixes:

| Publisher | Prefix | Example |
|-----------|--------|---------|
| Vituity (vit_) | `94993xxxx` | `949930000` = Critical |
| CR10E (cr10e_) | `82839xxxx` | `828390000` = Open |

### Field Type Gotchas

- **Picklist/Choice fields are INTEGERS**, not strings. Must map text values to numeric constants.
- **Integer fields** — Some fields named like decimals (e.g., `cr10e_timespenthours`) are actually INTEGER type. Use `Math.round()`.
- **String field length limits** — Auto-generated schema may not surface max length. Test with long values; truncate if needed (e.g., `.substring(0, 95)`).

### Entity Creation Pattern

```json
{
  "@odata.type": "Microsoft.Dynamics.CRM.EntityMetadata",
  "SchemaName": "vit_entityname",
  "DisplayName": { "@odata.type": "Microsoft.Dynamics.CRM.Label", "LocalizedLabels": [...] },
  "PrimaryNameAttribute": "vit_name",
  "OwnershipType": "UserOwned"
}
```

## API Patterns

### Headers (Always Required)

```
Authorization: Bearer $DATAVERSE_TOKEN
Content-Type: application/json
Accept: application/json
OData-MaxVersion: 4.0
OData-Version: 4.0
Prefer: return=representation    # For POST/PATCH to get created record
```

### CRUD Operations

```bash
# Create
POST /api/data/v9.2/{entity_set}

# Read
GET /api/data/v9.2/{entity_set}?$select=field1,field2&$top=10

# Read with relationships
GET /api/data/v9.2/{entity_set}(guid)?$expand=relationship_name

# Update
PATCH /api/data/v9.2/{entity_set}(guid)

# Delete
DELETE /api/data/v9.2/{entity_set}(guid)
```

## Entity Metadata Discovery

```bash
# Get entity set name
GET /api/data/v9.2/EntityDefinitions?$filter=LogicalName eq 'entity_name'&$select=EntitySetName,LogicalName

# Get entity attributes
GET /api/data/v9.2/EntityDefinitions(LogicalName='entity_name')/Attributes?$select=LogicalName,AttributeType

# Get picklist/choice field options
GET /api/data/v9.2/EntityDefinitions(LogicalName='entity_name')/Attributes(LogicalName='field_name')/Microsoft.Dynamics.CRM.PicklistAttributeMetadata?$expand=OptionSet($select=Options)
```

### Metadata API Limitations

- `$filter=startswith(LogicalName,'prefix_')` returns **HTTP 501 Not Implemented** on EntityDefinitions
- Must query each entity individually: `$filter=LogicalName eq 'specific_entity'`
- Use separate requests per entity for batch metadata discovery

## Code App Generated Types

Power Apps Code Apps (`pac code add-data-source`) auto-generate:

```
src/generated/
├── models/          # TypeScript interfaces with choice field maps
├── services/        # CRUD operations (getAll, get, create, update, delete)
├── hooks/           # React Query hooks (useJiraItem, etc.) — Copilot apps only
└── validators/      # Input validators — Copilot apps only
```

### Service API Pattern (Auto-Generated)

```typescript
import { EntityService } from './generated/services/EntityService';

// Read with OData options
const result = await EntityService.getAll({
  select: ['field1', 'field2'],
  filter: "field1 eq 949930000",
  top: 50
});

// CRUD
await EntityService.create({ field1: "value" });
await EntityService.update(recordId, { field1: "new value" });
await EntityService.delete(recordId);
```

### Copilot-Built vs PAC-Scaffolded Code Apps

| Feature | PAC-Scaffolded | Copilot-Built |
|---------|---------------|---------------|
| SDK | `@microsoft/power-apps` | Custom `app-gen-sdk/` |
| Generated files | models + services | models + services + hooks + validators |
| UI library | Manual (any) | shadcn/ui + TanStack Query |
| Data layer | Standard Power Apps SDK | Custom data client (Dataverse, SharePoint, in-memory) |
| Source access | Local (you build it) | Via `codeAppSourceUri` extraction |

## Field Casing Rules

| Property Type | Casing | Example |
|---------------|--------|---------|
| Structural columns | lowercase | `vit_name`, `vit_status` |
| Navigation properties | Mixed case as defined | `vit_project_phases` |
| Lookup value (in response) | `_fieldname_value` | `_vit_project_value` |
| System fields | lowercase | `createdon`, `modifiedon`, `statecode` |
| Formatted value annotation | As-is OData annotation | `@OData.Community.Display.V1.FormattedValue` |

When using `$select` with lookup columns, use the `_fieldname_value` format to retrieve the GUID of the related record:

```bash
# Selecting a lookup field — use _fieldname_value format
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcphases?\$select=vit_name,_vit_project_value" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

The response will contain `_vit_project_value` as the related record GUID. To get the display name, add the formatted value annotation header:
`Prefer: odata.include-annotations="OData.Community.Display.V1.FormattedValue"`

## $expand Patterns

### Custom Navigation (1:N parent → children)

```bash
# Expand child phases from a project record
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcprojects(guid)?\$expand=vit_sdlcproject_vit_sdlcphases(\$select=vit_name,vit_status)" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

### System Navigation (createdby, owninguser)

```bash
# Expand the user who created the record
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlcprojects(guid)?\$expand=createdby(\$select=fullname,internalemailaddress)" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

### N:N Relationships (Web API only)

```bash
# Expand findings associated with a control (N:N)
curl "https://{org}.crm.dynamics.com/api/data/v9.2/vit_sdlccontrols(guid)?\$expand=vit_sdlccontrol_vit_sdlcfindings(\$select=vit_name,vit_severity)" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"
```

**Note:** N:N `$expand` via Web API is supported but the Python SDK (`dataverse-client`) does NOT support N:N expand. Use direct Web API calls for N:N relationship traversal.

## Metadata Propagation Delay

After creating entities, columns, or relationships via the metadata API, there is a **1–5 second delay** before the changes are visible to subsequent API calls.

**Recovery steps:**

1. **Wait and retry** — Add a 2–5 second sleep before the next metadata-dependent call.
2. **Query EntityDefinitions to confirm** — Poll `EntityDefinitions?$filter=LogicalName eq '{name}'` until the entity appears.
3. **Call PublishXml** — Force publish customizations to make changes active immediately:

```bash
curl -X POST "https://{org}.crm.dynamics.com/api/data/v9.2/PublishXml" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"ParameterXml": "<importexportxml><entities><entity>vit_newentity</entity></entities></importexportxml>"}'
```
