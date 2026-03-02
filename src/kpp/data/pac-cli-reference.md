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

## Key Limitations

- **PAC CLI CANNOT create Model-Driven Apps** — use Web API or Maker Portal
- **PAC CLI CANNOT create entities** — use Web API
- **Canvas Apps** require `--processCanvasApps` flag for pack/unpack
