# PAC CLI Reference

## Authentication

```powershell
# Create auth profile
pac auth create --environment https://{org}.crm.dynamics.com

# List auth profiles
pac auth list

# Check current org
pac org who
```

## Solution Operations

### Export Solution

```powershell
pac solution export --name "SolutionName" --path ./export --managed false
```

### Unpack for Git

```powershell
pac solution unpack --zipfile ./export/SolutionName.zip --folder ./src --processCanvasApps
```

### Pack Solution

```powershell
pac solution pack --zipfile ./build/SolutionName.zip --folder ./src --processCanvasApps
```

### Import Solution

```powershell
pac solution import --path ./build/SolutionName.zip --publish-changes
```

### List Solutions

```powershell
pac solution list
```

## PAC CLI vs Web API Decision Matrix

| Task | Tool | Reason |
|------|------|--------|
| Solution export/import | PAC CLI | Best practice for ALM |
| Solution pack/unpack | PAC CLI | Git-friendly format |
| Entity creation | Web API | PAC cannot create entities |
| Record CRUD | Web API | Standard REST operations |
| Model-Driven Apps | **Maker Portal** | PAC/Web API have limitations |
| Cloud Flows | Web API | Full control over definition |
| Canvas Apps | PAC CLI | Pack/unpack supported |

## Full Deployment Workflow

1. **Verify auth:**
   ```powershell
   pac auth list
   pac org who
   ```

2. **Export from environment:**
   ```powershell
   pac solution export --name "SolutionName" --path ./export --managed false
   ```

3. **Unpack for Git:**
   ```powershell
   pac solution unpack --zipfile ./export/SolutionName.zip --folder ./src --processCanvasApps
   ```

4. **Pack from source:**
   ```powershell
   pac solution pack --zipfile ./build/SolutionName.zip --folder ./src --processCanvasApps
   ```

5. **Import & publish:**
   ```powershell
   pac solution import --path ./build/SolutionName.zip --publish-changes
   ```

6. **Verify:**
   ```powershell
   pac solution list
   ```

## Version Management

Before import, update version in `{solution}/src/Other/Solution.xml`:

```xml
<Version>1.X.0.0</Version>
```

## Code App Commands (pac code)

```powershell
# Initialize new Code App
pac code init --displayname "App Name"

# Add Dataverse table (generates typed models & services)
pac code add-data-source -a dataverse -t vit_sdlcfindings

# Build and deploy
npm run build
pac code push -s "Solution Friendly Name"   # Uses FRIENDLY name, not unique name

# Local dev with hot reload
pac code run    # or: npm run dev
```

**CRITICAL:** `pac code` is PUSH-ONLY. There is no clone, download, or pull command.

### New npm CLI (SDK v1.0.4+, replacing pac code)

```bash
npx power-apps init --displayName "App Name" --environmentId <env-id>
npx power-apps run
npx power-apps push
```

Same 3 commands. No download/clone capability.

## Code App Source Extraction (Workaround)

Since Code Apps are push-only, extracting source requires the **Power Apps Management API**.

### Step-by-step

```bash
# 1. Get token (resource MUST be service.powerapps.com, NOT api.powerapps.com)
PA_TOKEN=$(az account get-access-token --resource https://service.powerapps.com/ --query accessToken -o tsv)

# 2. List apps in environment
curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps?api-version=2016-11-01&%24filter=environment%20eq%20%27{ENV_ID}%27" \
  -H "Authorization: Bearer $PA_TOKEN" > apps.json

# 3. Get app details (contains source URI)
curl -s "https://api.powerapps.com/providers/Microsoft.PowerApps/apps/{APP_ID}?api-version=2016-11-01" \
  -H "Authorization: Bearer $PA_TOKEN" > detail.json
# Extract: properties.appUris.codeAppSourceUri.value

# 4. Download source (ZIP archive)
curl -s "$SOURCE_URI" -o source.zip
mkdir app-source && cd app-source && unzip ../source.zip
```

### API Properties

| Property | Content |
|----------|---------|
| `appUris.codeAppPackageUri` | Compiled build output (minified JS/CSS) |
| `appUris.codeAppSourceUri` | **Full TypeScript/React source** (ZIP) |
| CanvasAppType (in meta.xml) | `4` = Code App, `0`/`1` = Canvas App |

### Token Resources for Different APIs

| API | Token Resource |
|-----|---------------|
| Dataverse Web API | `https://{org}.crm.dynamics.com/` |
| Power Apps Management API | `https://service.powerapps.com/` |
| WRONG (InvalidAuthenticationAudience) | `https://api.powerapps.com/` |

### Why pac canvas download Fails for Code Apps

`pac canvas download` returns "Make sure you are an owner" for Code Apps because it only supports CanvasAppType 0/1, not type 4 (Code Apps). The Power Apps Management API is the only path to source extraction.

## Canvas App Commands

```powershell
pac canvas list                                   # Lists ALL apps including Code Apps
pac canvas download --name "AppName" -d ./output  # Canvas apps ONLY (not Code Apps)
pac canvas pack --sources ./src --msapp out.msapp  # Pack canvas sources
pac canvas unpack --msapp app.msapp --sources ./src
```

## Key Limitations

- **PAC CLI CANNOT create Model-Driven Apps** — use Web API or Maker Portal
- **PAC CLI CANNOT create entities** — use Web API
- **PAC code is PUSH-ONLY** — no clone/download/pull for Code Apps
- **pac canvas download** — fails for Code Apps (CanvasAppType=4)
- **Canvas Apps** require `--processCanvasApps` flag for pack/unpack
- **pac code push -s** — uses friendly name, not unique name; may not add to solution (bug)

## Windows/MINGW64 Bash Quirks

```bash
# Resolve PAC CLI path in bash (LOCALAPPDATA doesn't exist in MINGW)
LOCALAPPDATA=$(cmd.exe //c "echo %LOCALAPPDATA%" 2>/dev/null | tr -d '\r')
"$LOCALAPPDATA/Microsoft/PowerAppsCLI/pac.launcher.exe" <command>

# OData $ params get double-escaped in bash — URL-encode instead
# WRONG: $filter=xxx (bash interprets $filter as variable)
# RIGHT: %24filter=xxx (URL-encoded)

# No /dev/stdin on Windows — use temp files for piping
curl -s "$URL" > /c/Users/me/tmp.json
node -e "const d=JSON.parse(require('fs').readFileSync('C:/Users/me/tmp.json','utf8')); ..."
```

## Copilot Agent Status

Check the deployment and runtime status of a Copilot Studio agent in a specific environment:

```powershell
# Check status of all copilot agents in an environment
pac copilot status --environment https://{org}.crm.dynamics.com

# Check status of a specific copilot agent by name or ID
pac copilot status --environment https://{org}.crm.dynamics.com --copilot "My Agent Name"
```

Use `pac copilot status` to verify that a Copilot Studio agent is published and active before testing integrations, or to diagnose why an agent is not responding in a given environment.

## Adding Components to Solutions

Use `pac solution add-solution-component` to add existing customization components to a solution without exporting and reimporting.

```powershell
# Add an entity (component type 1)
pac solution add-solution-component --solution-unique-name "VitSDLCSecurity" --component-type 1 --component-id "vit_sdlcprojects"

# Add a specific form (component type 24) by object ID
pac solution add-solution-component --solution-unique-name "VitSDLCSecurity" --component-type 24 --component-id "00000000-0000-0000-0000-000000000001"

# Add a specific view/saved query (component type 26) by object ID
pac solution add-solution-component --solution-unique-name "VitSDLCSecurity" --component-type 26 --component-id "00000000-0000-0000-0000-000000000002"
```

### Component Type Codes

| Code | Component Type |
|------|---------------|
| 1 | Entity (Table) |
| 2 | Attribute (Column) |
| 9 | OptionSet (Choice) |
| 10 | Relationship |
| 24 | SystemForm (Form) |
| 26 | SavedQuery (View) |
| 29 | Workflow (Cloud Flow) |
| 300 | Canvas App |

## Publisher Creation Rules

**NEVER use the `"new"` prefix** when creating a publisher. The `"new"` prefix is reserved by Microsoft and will cause deployment conflicts and schema collisions.

```powershell
# CORRECT — use your organization's prefix
pac solution init --publisher-name "Vituity" --publisher-prefix "vit" --outputDirectory ./src

# CORRECT — another valid custom prefix
pac solution init --publisher-name "Contoso" --publisher-prefix "con" --outputDirectory ./src

# WRONG — "new" prefix is reserved by Microsoft
pac solution init --publisher-name "NewPublisher" --publisher-prefix "new" --outputDirectory ./src
```

If you inherit a solution that uses the `"new"` prefix, create a new publisher with a proper prefix and migrate components before any new development.
