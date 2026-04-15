# Declarative Agent Manifest Reference

## Architecture Overview

```
manifest.json                    (Teams app manifest — schema v1.18)
└── copilotAgents.declarativeAgents[0]
    └── file: declarativeAgent.json   (agent manifest — schema v1.6)
        ├── instructions              (system prompt, max 8000 chars)
        ├── capabilities[]            (WebSearch, SharePoint, Dataverse, etc.)
        ├── conversation_starters[]   (suggested prompts shown to user)
        └── actions[]
            └── file: plugin.json    (plugin manifest — schema v2.4)
                ├── functions[]
                └── runtimes[]
                    └── spec: openapi.yaml  (or MCP server config)
```

**Key constraint:** Only **one** declarative agent per Teams app manifest. If you need multiple agents, create separate app packages.

---

## App Manifest (manifest.json)

Schema version: `1.18` (minimum for declarative agents)

```json
{
  "$schema": "https://developer.microsoft.com/json-schemas/teams/v1.18/MicrosoftTeams.schema.json",
  "manifestVersion": "1.18",
  "version": "1.0.0",
  "id": "00000000-0000-0000-0000-000000000001",
  "packageName": "com.contoso.hr-assistant",
  "developer": {
    "name": "Contoso HR",
    "websiteUrl": "https://contoso.com",
    "privacyUrl": "https://contoso.com/privacy",
    "termsOfUseUrl": "https://contoso.com/terms"
  },
  "name": {
    "short": "HR Assistant",
    "full": "Contoso HR Assistant Agent"
  },
  "description": {
    "short": "HR policy and benefits assistant",
    "full": "An AI assistant that answers HR questions, looks up policies, and helps with leave requests using your company HR knowledge base."
  },
  "icons": {
    "outline": "outline.png",
    "color": "color.png"
  },
  "accentColor": "#0078D4",
  "copilotAgents": {
    "declarativeAgents": [
      {
        "id": "hr-assistant",
        "file": "declarativeAgent.json"
      }
    ]
  },
  "validDomains": [
    "contoso.com"
  ]
}
```

**Notes:**
- `id` in manifest root is the Teams app ID (GUID) — must be unique per tenant
- `copilotAgents.declarativeAgents` array accepts only **one entry**
- `accentColor` appears in the M365 Copilot app picker
- `validDomains` must include all domains called by plugin actions

---

## Agent Manifest (declarativeAgent.json)

Schema version: `v1.6`

```json
{
  "$schema": "https://aka.ms/json-schemas/copilot-extensions/v2.1/declarative-agent.schema.json",
  "version": "v1.6",
  "name": "HR Assistant",
  "description": "Answers HR questions, looks up policies, and helps with leave requests.",
  "instructions": "You are an HR assistant for Contoso employees. You help with:\n- Leave and vacation balance inquiries\n- HR policy lookups (use the company SharePoint knowledge)\n- Benefits enrollment questions\n- Onboarding task tracking\n\nAlways cite the source document when referencing policies. If a question requires manager approval, remind the user to consult their manager. Do not provide legal or medical advice. Keep responses concise and professional.\n\nWhen a user asks about their leave balance, use the get_leave_balance action. When they want to submit a leave request, use the submit_leave_request action.",
  "capabilities": [
    {
      "name": "OneDriveAndSharePoint",
      "items_by_url": [
        {
          "url": "https://contoso.sharepoint.com/sites/HR"
        },
        {
          "url": "https://contoso.sharepoint.com/sites/Benefits"
        }
      ]
    },
    {
      "name": "WebSearch"
    },
    {
      "name": "GraphConnectors",
      "connections": [
        {
          "connection_id": "hrPoliciesConnector"
        }
      ]
    }
  ],
  "conversation_starters": [
    {
      "title": "Check Leave Balance",
      "text": "What is my current vacation balance?"
    },
    {
      "title": "Request Time Off",
      "text": "I want to request leave from July 14 to July 18"
    },
    {
      "title": "Benefits Enrollment",
      "text": "When does benefits enrollment open and what plans are available?"
    },
    {
      "title": "Onboarding Checklist",
      "text": "What do I need to complete in my first week?"
    }
  ],
  "actions": [
    {
      "id": "hr-api-plugin",
      "file": "hr-plugin.json"
    }
  ]
}
```

**Instructions Field Limits:**
- Maximum **8000 characters**
- Use newlines (`\n`) for structure — markdown headers are supported
- Be specific about when to use each action
- Describe what the agent should and should NOT do
- Include tone/persona guidance

---

## Capabilities Reference

| Capability | Description | License Required |
|-----------|-------------|-----------------|
| `WebSearch` | Searches Bing for public web content | Included in M365 Copilot |
| `OneDriveAndSharePoint` | Searches user's OneDrive and specified SharePoint sites | Included in M365 Copilot |
| `GraphConnectors` | Searches Microsoft Graph connector indexes | M365 Copilot + Graph connector setup |
| `Dataverse` | Queries Dataverse tables using natural language | Power Platform license + M365 Copilot |
| `GraphicArt` | Generates images using AI (Designer) | Included in M365 Copilot |
| `CodeInterpreter` | Executes Python code, analyzes data, creates charts | Included in M365 Copilot |
| `TeamsMessages` | Reads Teams messages the user has access to | Included in M365 Copilot |
| `Email` | Reads user's emails from Outlook | Included in M365 Copilot |
| `People` | Looks up people in the organization directory | Included in M365 Copilot |
| `Meetings` | Reads meeting transcripts and summaries | M365 Copilot + meeting recording enabled |

### OneDriveAndSharePoint Configuration Options

```json
// Option 1: Specific URLs (restricts search to those sites/folders)
{
  "name": "OneDriveAndSharePoint",
  "items_by_url": [
    { "url": "https://contoso.sharepoint.com/sites/HR/Shared Documents" },
    { "url": "https://contoso-my.sharepoint.com/personal/user_contoso_com/Documents/Shared" }
  ]
}

// Option 2: No restriction (searches all content user has access to)
{
  "name": "OneDriveAndSharePoint"
}
```

### Dataverse Configuration

```json
{
  "name": "Dataverse",
  "powerapp_ids": [
    "00000000-0000-0000-0000-000000000002"
  ]
}
```

---

## Plugin Manifest (plugin.json)

Schema version: `v2.4`

```json
{
  "$schema": "https://aka.ms/json-schemas/copilot-extensions/v2.1/plugin.schema.json",
  "schema_version": "v2.4",
  "name_for_human": "HR API",
  "description_for_human": "Provides access to HR data including leave balances and leave request submission.",
  "description_for_model": "Use this plugin to retrieve employee leave balances and submit leave requests. Always confirm details with the user before submitting a leave request.",
  "functions": [
    {
      "name": "get_leave_balance",
      "description": "Retrieves the current leave balance for the authenticated employee, including vacation days, sick days, and personal days remaining.",
      "parameters": {
        "type": "object",
        "properties": {
          "leave_type": {
            "type": "string",
            "description": "Type of leave to query. Options: 'vacation', 'sick', 'personal', 'all'. Default: 'all'",
            "enum": ["vacation", "sick", "personal", "all"]
          }
        }
      },
      "returns": {
        "type": "object",
        "description": "Leave balance object with remaining days per leave type"
      }
    },
    {
      "name": "submit_leave_request",
      "description": "Submits a new leave request for the authenticated employee. Requires start date, end date, and leave type. Confirm all details with the user before calling this function.",
      "parameters": {
        "type": "object",
        "required": ["start_date", "end_date", "leave_type"],
        "properties": {
          "start_date": {
            "type": "string",
            "description": "Leave start date in ISO 8601 format (YYYY-MM-DD)"
          },
          "end_date": {
            "type": "string",
            "description": "Leave end date in ISO 8601 format (YYYY-MM-DD)"
          },
          "leave_type": {
            "type": "string",
            "description": "Type of leave: 'vacation', 'sick', or 'personal'",
            "enum": ["vacation", "sick", "personal"]
          },
          "reason": {
            "type": "string",
            "description": "Optional reason for leave request"
          }
        }
      },
      "returns": {
        "type": "object",
        "description": "Confirmation object with request ID and status"
      }
    }
  ],
  "runtimes": [
    {
      "type": "OpenApi",
      "auth": {
        "type": "OAuthPluginVault",
        "reference_id": "hr-api-oauth"
      },
      "spec": {
        "url": "openapi.yaml"
      },
      "run_for_functions": ["get_leave_balance", "submit_leave_request"]
    }
  ]
}
```

---

## Runtime Types

| Type | Description | When to Use |
|------|-------------|-------------|
| `OpenApi` | Calls a REST API described by an OpenAPI (Swagger) YAML/JSON file | Standard REST APIs with OpenAPI docs |
| `RemoteMCPServer` | Connects to a remote MCP (Model Context Protocol) server | MCP-compatible tool servers |
| `LocalPlugin` | Uses a locally defined function (for testing/development) | Local dev only, not for production |

### MCP Server Runtime Example

```json
{
  "runtimes": [
    {
      "type": "RemoteMCPServer",
      "auth": {
        "type": "OAuthPluginVault",
        "reference_id": "mcp-server-oauth"
      },
      "spec": {
        "url": "https://api.contoso.com/mcp",
        "transport": "sse"
      },
      "run_for_functions": ["get_leave_balance", "submit_leave_request"]
    }
  ]
}
```

---

## Auth Options

| Auth Type | Description | When to Use |
|-----------|-------------|-------------|
| `None` | No authentication | Public APIs, demo/dev environments |
| `OAuthPluginVault` | OAuth 2.0 via Microsoft 365 vault | Production APIs requiring user identity |
| `ApiKeyPluginVault` | API key stored in M365 vault | APIs using API key authentication |

### OAuthPluginVault Configuration

```json
{
  "auth": {
    "type": "OAuthPluginVault",
    "reference_id": "hr-api-oauth"
  }
}
```

The `reference_id` maps to an OAuth registration in the Teams Developer Portal. Register the OAuth app at https://dev.teams.microsoft.com/home under Apps → [Your App] → Plugin OAuth configuration.

### ApiKeyPluginVault Configuration

```json
{
  "auth": {
    "type": "ApiKeyPluginVault",
    "reference_id": "hr-api-key"
  }
}
```

---

## Deployment Steps

### 1. Provision

```bash
# Using Teams Toolkit (VS Code extension or CLI)
teamsapp provision --env dev

# Or manually:
# 1. Register app in Azure Entra ID (for OAuth)
# 2. Create Teams app in Developer Portal
# 3. Upload app package to Teams Admin Center
```

### 2. Test

```bash
# Sideload for personal testing (requires sideloading enabled in tenant)
teamsapp deploy --env dev

# Or zip the app package and upload via Teams:
# Teams → Apps → Manage your apps → Upload an app → Upload a custom app
```

**Test in M365 Copilot:**
1. Open Microsoft Teams → Chat → Microsoft 365 Copilot
2. Click the plugin icon (puzzle piece)
3. Find your agent and enable it
4. Test with conversation starters

### 3. Debug

```bash
# View agent invocation logs
teamsapp preview --env dev --m365-host copilot

# Check plugin invocations in Developer Portal:
# dev.teams.microsoft.com → Apps → [App] → App features → Copilot extension → Test
```

**Common Issues:**
- `400 Bad Request`: OpenAPI spec mismatch with actual API
- `401 Unauthorized`: OAuth registration misconfigured
- Agent not finding plugin: Check `run_for_functions` matches function names exactly
- Capability not working: Verify user has required M365 Copilot license

### 4. Distribute

```bash
# Package for submission
teamsapp package --env prod

# Submit to Microsoft 365 App Store (admin-managed):
# 1. Zip: manifest.json + declarativeAgent.json + plugin.json + openapi.yaml + icons
# 2. Go to Teams Admin Center → Teams apps → Manage apps → Upload
# 3. For org-wide: Teams Admin Center → Setup policies → Add app

# For public AppSource submission:
# Partner Center → Office Store → Submit new app
```

**Pre-submission Checklist:**
- [ ] All icon sizes correct (outline: 32×32 white, color: 192×192)
- [ ] `validDomains` includes all API domains
- [ ] Instructions under 8000 characters
- [ ] All function descriptions are clear and accurate
- [ ] OAuth redirect URIs registered correctly
- [ ] Privacy policy and terms URLs are live
- [ ] App tested in production M365 Copilot environment
