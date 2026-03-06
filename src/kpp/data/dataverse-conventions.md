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
