# Canvas App YAML Format Reference

## Overview

Canvas apps can be authored as `.pa.yaml` files — a human-readable YAML format that maps directly to Power Apps canvas controls and formulas. This file documents the syntax rules, control library, layout patterns, and tooling workflow for YAML-based canvas app development.

Reference: https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/power-apps-yaml-formula

---

## YAML Syntax Rules

### Multi-line Formulas

Use `|-=` prefix for multi-line Power Fx formulas. This is required for any formula that spans multiple lines:

```yaml
OnSelect: |-=
  UpdateContext({
    isLoading: true,
    selectedItem: Gallery1.Selected
  });
  Navigate(DetailScreen, ScreenTransition.Fade)
```

Single-line formulas do NOT need the prefix:

```yaml
Text: ="Hello, " & User().FullName
Visible: =IsAdmin
```

### Record Literal Quoting

Always quote record literals to prevent YAML parser errors with curly braces:

```yaml
# CORRECT
DefaultSelectedItems: ="{ Id: 1, Name: 'Default' }"

# WRONG — YAML will misinterpret the braces
DefaultSelectedItems: ={ Id: 1, Name: 'Default' }
```

### Date Formatting

Use lowercase `mm` for minutes, NOT `mm`. Power Fx date format strings are case-sensitive:

| Token | Meaning | Example |
|-------|---------|---------|
| `yyyy` | 4-digit year | 2026 |
| `MM` | 2-digit month | 04 |
| `dd` | 2-digit day | 15 |
| `HH` | 24-hour hours | 14 |
| `mm` | Minutes (lowercase!) | 30 |
| `ss` | Seconds | 00 |

```yaml
# CORRECT
Text: =Text(Now(), "yyyy-MM-dd HH:mm")

# WRONG — MM in time position means month, not minutes
Text: =Text(Now(), "yyyy-MM-dd HH:MM")
```

---

## Layout Modes

### ManualLayout

Fixed pixel positioning. Use for precise, designer-controlled layouts:

```yaml
Screen1:
  Layout: ManualLayout
  Children:
    - HeaderLabel:
        Control: Label
        Properties:
          X: =0
          Y: =0
          Width: =Parent.Width
          Height: =64
          Text: ="Dashboard"
```

### AutoLayout

Responsive stacking layout. Use for adaptive, content-driven screens:

```yaml
Screen1:
  Layout: AutoLayout
  Properties:
    Direction: =LayoutDirection.Vertical
    Gap: =16
    Padding: =24
  Children:
    - ContentContainer:
        Control: GroupContainer
        Properties:
          LayoutMode: =LayoutMode.Auto
```

### Child Properties in AutoLayout

Children in AutoLayout containers support `LayoutSizeType` for responsive sizing:

```yaml
- FlexChild:
    Control: Label
    Properties:
      LayoutSizeType: =LayoutSizeType.Grow    # fills remaining space
      LayoutMinWidth: =200
```

---

## Control Library

### ModernCard

A clickable container — use ModernCard instead of GroupContainer when you need click interaction. GroupContainer CANNOT be clicked.

```yaml
- ProjectCard:
    Control: ModernCard
    Properties:
      Width: =320
      Height: =180
      OnSelect: |-=
        Set(selectedProject, ThisItem);
        Navigate(ProjectDetailScreen)
      Fill: =RGBA(255, 255, 255, 1)
      Shadow: =Shadow.Large
    Children:
      - CardTitle:
          Control: Label
          Properties:
            Text: =ThisItem.Name
            FontWeight: =FontWeight.Bold
            Size: =18
```

> **CRITICAL:** `GroupContainer` does not fire `OnSelect`. Always use `ModernCard` for any container that users need to click.

### Avatar

Displays a user photo or initials fallback:

```yaml
- UserAvatar:
    Control: Avatar
    Properties:
      Image: =User().Image
      Text: =User().FullName     # shown as initials if no image
      Size: =AvatarSize.Medium   # XSmall | Small | Medium | Large | ExtraLarge
      Shape: =AvatarShape.Circular
```

### Badge

Status indicator with color-coded appearance:

```yaml
- StatusBadge:
    Control: Badge
    Properties:
      Text: =ThisItem.Status
      Appearance: |-=
        Switch(ThisItem.Status,
          "Active", BadgeAppearance.Success,
          "Pending", BadgeAppearance.Warning,
          "Closed", BadgeAppearance.Subtle,
          BadgeAppearance.Informative
        )
```

### Progress

Linear or circular progress indicator:

```yaml
- UploadProgress:
    Control: Progress
    Properties:
      Value: =uploadPercentage          # 0–100
      Shape: =ProgressShape.Linear      # Linear | Circular
      Thickness: =ProgressThickness.Large
      Color: =Color.Blue
```

### ModernTabList

Tab navigation control. Bind to a collection for dynamic tabs:

```yaml
- MainTabs:
    Control: ModernTabList
    Properties:
      Items: =["Overview", "Tasks", "Files", "Settings"]
      DefaultSelectedItems: =["Overview"]
      OnChange: =UpdateContext({activeTab: Self.Selected.Value})
      SelectionMode: =TabSelectionMode.Single
```

### GroupContainer

Use for visual grouping and layout only — NOT for click targets:

```yaml
- MetricsGroup:
    Control: GroupContainer
    Properties:
      LayoutMode: =LayoutMode.Auto
      Direction: =LayoutDirection.Horizontal
      Gap: =16
      Fill: =RGBA(245, 245, 250, 1)
      BorderRadius: =8
```

---

## State Management via OnVisible

Initialize screen state in `OnVisible`. This is the canonical pattern for screen-level state — avoid `App.OnStart` for screen-specific data:

```yaml
DashboardScreen:
  Properties:
    OnVisible: |-=
      UpdateContext({
        isLoading: true,
        selectedFilter: "All",
        pageIndex: 1
      });
      Set(projectList, Filter(Projects, Status = selectedFilter));
      UpdateContext({isLoading: false})
```

For cross-screen shared state, use `Set()` with global variables prefixed with `g_`:

```yaml
OnSelect: =Set(g_currentUser, LookUp(Users, Email = User().Email))
```

---

## Design Guide

### Bold Aesthetics

Canvas apps should feel modern and intentional. Avoid flat, generic UI:

- Use `Shadow.Large` on cards and panels
- Use `BorderRadius` of 8–12px on containers
- Prefer `Fill` backgrounds over white-on-white
- Add `Gap` spacing (16–24px) between content sections

### Typography

| Role | Font Size | Font Weight |
|------|-----------|-------------|
| Screen header | 28–32px | Bold |
| Section heading | 20–24px | Semibold |
| Card title | 16–18px | Bold |
| Body / labels | 14–16px | Regular |
| Captions / metadata | 12px | Regular |

```yaml
- ScreenTitle:
    Control: Label
    Properties:
      Text: ="Project Dashboard"
      Size: =28
      FontWeight: =FontWeight.Bold
      Color: =RGBA(16, 24, 40, 1)    # near-black for high contrast
```

### Dominant + Accent Color Pattern

Define a primary palette at the App level and reference it throughout:

```yaml
# App-level globals (in App.OnStart)
Set(g_colorPrimary, RGBA(37, 99, 235, 1));    # dominant blue
Set(g_colorAccent, RGBA(249, 115, 22, 1));     # accent orange
Set(g_colorSurface, RGBA(248, 250, 252, 1));   # light background
Set(g_colorText, RGBA(15, 23, 42, 1));         # high-contrast text
```

Use consistent accent color for interactive elements (buttons, selected tabs, active badges) and the dominant color for primary actions and branding.

---

## Canvas Authoring MCP Server

The Canvas Authoring MCP server enables AI-driven canvas app generation directly in Claude Code or VS Code.

### Prerequisites

- .NET 10 SDK installed
- Access to a Power Apps environment
- Canvas Designer URL (from browser when editing a canvas app)

### Credential Extraction

Extract credentials from the Canvas Designer URL in your browser address bar:

```
https://make.powerapps.com/e/<ENV_ID>/canvasdesigner?appId=<APP_ID>&...
```

The MCP server uses these IDs to authenticate against the environment. No separate credential configuration is needed — the server piggybacks on your existing browser session.

### Claude Code Configuration

Add to `.mcp.json`:

```json
{
  "mcpServers": {
    "canvas-authoring": {
      "command": "dotnet",
      "args": [
        "run",
        "--project",
        "C:/path/to/canvas-authoring-mcp/CanvasAuthoringMcp.csproj"
      ],
      "env": {
        "CANVAS_APP_ID": "<APP_ID>",
        "ENVIRONMENT_ID": "<ENV_ID>"
      }
    }
  }
}
```

### VS Code Configuration

Add to `.vscode/settings.json`:

```json
{
  "mcp.servers": {
    "canvas-authoring": {
      "command": "dotnet run --project C:/path/to/canvas-authoring-mcp"
    }
  }
}
```

### Verification Tools

Use these MCP tools to verify the app state after generation:

| Tool | Purpose |
|------|---------|
| `list_controls` | Enumerate all controls and their types |
| `list_data_sources` | Confirm all data connections are present |
| `list_apis` | Show API connections available in the app |

---

## Compilation Workflow

Follow this cycle when building or modifying canvas apps via YAML:

1. **Generate** — Write or update the `.pa.yaml` file
2. **Compile** — Submit to the Canvas Authoring MCP server for compilation
3. **Fix** — Address any validation errors (type mismatches, unknown controls, formula syntax)
4. **Recompile** — Re-submit after fixes
5. **Verify** — Run `list_controls` and `list_data_sources` to confirm correct output

```bash
# Compile via PAC CLI (when not using MCP)
pac canvas pack --sources ./src --msapp ./output/MyApp.msapp

# Unpack for editing
pac canvas unpack --msapp ./MyApp.msapp --sources ./src
```

### Common Compilation Errors

| Error | Cause | Fix |
|-------|-------|-----|
| `Unknown control type` | Typo in Control name | Check exact casing in docs |
| `Formula parse error` | Missing `|-=` prefix | Add `|-=` to multi-line formulas |
| `Property not found` | Incorrect property name | Verify property in control spec |
| `Type mismatch` | Wrong value type for property | Check expected type (Text, Number, Boolean) |
| `Circular reference` | Self-referencing formula | Break cycle with UpdateContext |
