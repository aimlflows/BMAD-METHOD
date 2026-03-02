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

All choice values use publisher-specific prefix (e.g., `94993xxxx`).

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
```
