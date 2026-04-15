# Tool Routing Matrix — Dataverse & Power Platform

Use this matrix to decide **which tool to reach for first** for any given operation. Wrong tool choices cause unnecessary complexity, auth friction, and brittle automation.

---

## Priority Hierarchy

When multiple tools can do the same job, apply this order:

```
MCP  >  Python SDK  >  Web API  >  PAC CLI  >  VS Code Extension  >  Maker Portal
```

| Priority | Tool | Use When |
|---|---|---|
| 1 | **MCP (kyros-mcp)** | Agent-driven automation, orchestration pipelines, chat-based ops |
| 2 | **Python SDK** | Batch data operations, CSV imports, scripted CRUD, analytics |
| 3 | **Web API (REST)** | Features the SDK doesn't expose ($apply, N:N expand, raw metadata) |
| 4 | **PAC CLI** | Solution ALM (pack/unpack/export/import), environment management |
| 5 | **VS Code Extension** | Interactive development, local PCF builds, solution explore |
| 6 | **Maker Portal** | One-off manual changes, prototyping, no-code form/view editing |

---

## Decision Matrix

| Operation | MCP | Python SDK | Web API | PAC CLI | VS Code Ext | Maker Portal |
|---|---|---|---|---|---|---|
| Read entity metadata | Good | — | **Best** | Good | Good | — |
| Query records | **Best** | **Best** | Good | — | — | — |
| Single record CRUD | **Best** | Good | Good | — | — | Good |
| Bulk create (100+ rows) | — | **Best** | Good | — | — | — |
| CSV import | — | **Best** | Good | — | — | — |
| Create entities/columns | Good | — | **Best** | Good | **Best** | Good |
| Create relationships | — | — | **Best** | Good | **Best** | Good |
| Form design (FormXml) | — | — | **Best** | Good | — | Good |
| View design (FetchXml/LayoutXml) | — | — | **Best** | Good | — | Good |
| Solution export | — | — | — | **Best** | Good | — |
| Solution import | — | — | — | **Best** | Good | — |
| Solution pack/unpack | — | — | — | **Best** | Good | — |
| Model-driven app create/update | — | — | Good | **Best** | — | **Best** |
| Copilot Studio agent edit/test | — | — | — | — | — | **Best** |
| Copilot Studio agent publish | — | — | — | **Best** | — | Good |
| Agent deployment status | **Best** | — | Good | Good | — | — |
| N:N relationship expand | — | — | **Best** | — | — | — |
| OData aggregation ($apply) | — | — | **Best** | — | — | — |
| Run custom actions/functions | **Best** | — | **Best** | — | — | — |

**Best** = optimal tool; **Good** = works but not ideal; **—** = not applicable or impractical.

---

## When to Use Each Tool

### MCP (kyros-mcp)
- Orchestrating multi-step workflows from an AI agent or pipeline
- Querying and mutating records as part of a larger automated task
- Getting deployment status or triggering agent publishes programmatically
- Anything that needs to be composed with other MCP tools in a session

### Python SDK (`PowerPlatform-Dataverse-Client`)
- Bulk data ingestion (100+ records at a time)
- CSV/Excel import jobs
- Scripted migrations between environments
- Complex queries needing post-processing with pandas
- Scheduled ETL jobs running in containers

### Web API (REST / curl / requests)
- Operations not exposed by the SDK: `$apply` aggregations, N:N expands
- Creating or modifying metadata: entities, columns, relationships
- Creating or updating FormXml and FetchXml/LayoutXml
- Publishing customizations (`PublishXml`, `PublishAllXml`)
- When you need raw HTTP control (custom headers, ETag concurrency)

### PAC CLI
- Exporting and importing managed/unmanaged solutions
- Packing a folder into a solution zip or unpacking a zip to source
- Deploying to CI/CD pipelines (GitHub Actions, Azure Pipelines)
- Managing environments and connections from the command line
- Publishing Copilot Studio agents to channels

### VS Code Extension (Power Platform Tools)
- Interactive solution explorer and entity browser
- PCF (PowerApps Component Framework) project scaffolding and build
- Local debugging of PCF components
- Side-by-side metadata editing with IntelliSense

### Maker Portal (make.powerapps.com)
- One-off manual customisations during development/prototyping
- Visual form and view designer (drag-and-drop)
- Copilot Studio agent editing, testing, and conversation flow design
- Business rule configuration
- Quick verification that deployed changes look correct

---

## Anti-Patterns

| Wrong | Right | Why |
|---|---|---|
| Loop of `client.create()` for 500 rows | `client.create_multiple()` in batches of 100 | Individual calls are ~10× slower; bulk batches requests |
| PAC CLI to query/update records | Python SDK or MCP | PAC is for ALM, not data manipulation |
| Python SDK for FormXml or FetchXml creation | Web API POST to `systemforms`/`savedqueries` | SDK has no metadata write APIs |
| Maker Portal to deploy to production | PAC CLI in a pipeline | Manual portal deploys are untracked, error-prone |
| Web API for bulk CSV import | Python SDK `create_multiple` | SDK handles auth refresh, retries, and batching |
| MCP for heavy batch ETL | Python SDK | MCP calls are interactive/conversational; SDK is built for throughput |
| `$expand` on N:N via Python SDK | Web API with navigation property | SDK does not support N:N expand |
| Hardcoding GUIDs in scripts | Alternate keys or lookup by name | GUIDs differ between environments; alternate keys are portable |
| Ignoring `Retry-After` on 429 | Honour header, sleep, then retry | Ignoring causes compounding rate-limit bans |
| Publishing after every single metadata change | Batch changes, publish once | Each publish is expensive; batch and publish once |
