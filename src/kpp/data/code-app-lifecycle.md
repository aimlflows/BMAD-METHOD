# Code App Lifecycle Reference

## Overview

Power Apps Code Apps are React/TypeScript apps built with Vite, connected to Dataverse, and deployed to Power Apps. Two distinct patterns exist depending on how the app was created.

## Two App Patterns

### PAC-Scaffolded Apps

Created via `pac code init` or `npx degit` from Microsoft template.

| Property | Value |
|----------|-------|
| SDK | `@microsoft/power-apps` v1.0.3+ |
| Vite Plugin | `@microsoft/power-apps-vite/plugin` (powerApps()) |
| Generated Code | `src/generated/models/` + `src/generated/services/` |
| Build Command | `tsc -b && vite build` |
| Push Command | `pac code push` or `npx power-apps push` |
| Lock File | `package-lock.json` (npm) |
| Add Data Source | `pac code add-data-source -a dataverse -t {entity}` |

### Copilot-Built Apps

Created via Copilot in Power Apps Studio, then source extracted.

| Property | Value |
|----------|-------|
| SDK | `@microsoft/power-apps` v0.5.2 (older, Copilot-managed) |
| UI Framework | shadcn/ui + Radix + TanStack Query/Table + Tailwind CSS |
| Custom SDK | `app-gen-sdk/` data layer (NOT standard Power Apps SDK) |
| Generated Code | `src/generated/hooks/` + `models/` + `services/` + `validators/` |
| Build Command | `tsc -p tsconfig.app.json --noEmit && vite build` |
| Push Command | `pac code push` |
| Lock File | `bun.lock` (use `bun install`) |
| Custom Vite Plugins | propagateQuery, messengerPreview, addControlIds, tailwindSafelist |
| Internal State | `.internal/app-state.json`, `data-model-config.json` |

## Forward Path: Dev -> Build -> Push

```
Edit source -> npm run build -> pac code push -> Verify in Power Apps
```

### Steps

1. **Setup:** `npm install` (or `bun install` for Copilot apps)
2. **Local Dev:** `npm run dev` (connects to REAL Dataverse - changes affect live data)
3. **Add Data Source:** `pac code add-data-source -a dataverse -t {entity}` (PAC-scaffolded only)
4. **Build:** `npm run build` (produces `dist/` with index.html + bundled JS/CSS)
5. **Deploy:** `pac code push` (reads appId from `power.config.json`)
6. **Verify:** Open app Play URL in Power Apps

### Prerequisites

- PAC CLI v1.46+ with active auth (`pac auth create --environment {url}`)
- `power.config.json` with valid `appId` and `environmentId`
- Power Apps Premium license for deployed app (local dev works without)

## Backward Path: Extract Source from Power Apps

```
Get token -> Find app -> Get codeAppSourceUri -> Download ZIP -> Unzip = full source
```

### Steps

1. **Authenticate:** Get token for `https://service.powerapps.com/` (NOT api.powerapps.com)
   ```bash
   PA_TOKEN=$(az account get-access-token --resource https://service.powerapps.com/ --query accessToken -o tsv)
   ```

2. **Find App:** List apps via Power Apps Management API
   ```bash
   curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps?api-version=2016-11-01&%24filter=environment%20eq%20%27{ENV_ID}%27" \
     -H "Authorization: Bearer $PA_TOKEN"
   ```

3. **Get Source URI:** Retrieve `codeAppSourceUri` from app details
   ```bash
   curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps/{APP_ID}?api-version=2016-11-01" \
     -H "Authorization: Bearer $PA_TOKEN" > app_detail.json
   ```
   Extract: `properties.appUris.codeAppSourceUri.value`

4. **Download & Extract:**
   ```bash
   curl -s "$SOURCE_URI" -o source.zip
   mkdir -p {output_dir} && cd {output_dir} && unzip -o ../source.zip
   ```

5. **Setup Local:** `npm install` (or `bun install`), verify `power.config.json`

6. **Verify Roundtrip:** `npm run build && pac code push`

### Key Properties in App Details Response

| Property | Description |
|----------|-------------|
| `appUris.codeAppSourceUri.value` | Full source code ZIP - THIS IS WHAT WE NEED |
| `appUris.codeAppPackageUri.value` | Compiled build output (minified JS/CSS) |
| `databaseReferences` | Connected Dataverse tables |
| `appPlayUri` | Play URL for the deployed app |

If `codeAppSourceUri` is missing, the app is NOT a Code App (e.g., classic Canvas App).

## Critical Knowledge

### pac code is PUSH-ONLY

- No `pac code clone`, `pac code pull`, or `pac code download` exists
- `pac canvas download` does NOT work for Code Apps (CanvasAppType=4)
- Source extraction MUST use the Power Apps Management API

### Token Resources

| API | Token Resource | Use For |
|-----|---------------|---------|
| Dataverse Web API | `https://{org}.crm.dynamics.com/` | Record CRUD, entity metadata |
| Power Apps Management | `https://service.powerapps.com/` | App listing, source extraction |
| **WRONG** | `https://api.powerapps.com/` | Returns `InvalidAuthenticationAudience` |

### Windows/MINGW64 Quirks

- URL-encode OData `$` as `%24` to avoid bash variable expansion
- No `/dev/stdin` — use temp files for piping curl output to Node.js
- PAC CLI path: `$LOCALAPPDATA/Microsoft/PowerAppsCLI/pac.launcher.exe`

### Choice Field Prefixes by Publisher

| Publisher | Prefix | Example |
|-----------|--------|---------|
| Vituity (vit_) | 94993xxxx | `949930000` = Critical |
| Default (cr10e_) | 82839xxxx | `828390001` = High |

## Known Apps

| App | ID | Type | Source Dir |
|-----|-----|------|-----------|
| SDLC Security Findings | `7b89dab0-750f-40ae-86d9-527c4ee3443d` | PAC-scaffolded | `sdlc-security-app/` |
| C2 Command Center (PIC) | `0f075d1a-bb6d-46ca-a645-9cb6f5586524` | Copilot-built | `pic-command-center/` |

## Connector Awareness

Code Apps connect to data sources via Power Platform connectors. See `code-app-connectors.md` for full reference.

### Connector-First Rule

**Always use Power Platform connectors, never direct API calls.** Code Apps run in a sandboxed environment that blocks direct HTTP requests to most external APIs. Use the appropriate connector instead:

| Need | Use Connector |
|------|---------------|
| Microsoft Teams messaging | Teams connector (PostMessageToConversation) |
| SharePoint lists/documents | SharePoint connector |
| Excel data | Excel Online (Business) connector |
| Azure DevOps work items | Azure DevOps connector (REST API v7.2) |
| Email/calendar | Office 365 connector |

Direct `fetch()` to external APIs will fail at runtime. Even APIs you control should be wrapped in a custom connector.

### Memory Bank Pattern

Code App projects maintain a memory bank (`.memory-bank/` directory or memory.md file) to track session context across multiple development sessions:

- **project-metadata.md** — App ID, environment, package versions
- **completion-steps.md** — What's been done, what's next
- **decisions.md** — Architectural choices and rationale

This enables resuming work after a context reset without losing progress.

### Reference

- [Power Platform connectors](https://learn.microsoft.com/en-us/connectors/overview)
- See `code-app-connectors.md` for per-connector patterns
