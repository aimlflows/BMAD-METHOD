# Code App Connectors Reference

## Overview

Power Automate Code Apps (and Power Apps low-code extensions) use connectors to communicate with external services. In the sandboxed runtime environment, **you must always use Power Platform connectors — never make direct API calls**.

> **CRITICAL:** Direct HTTP calls to external APIs are blocked in the Power Platform sandbox. All external communication must go through registered connectors.

Reference: https://learn.microsoft.com/en-us/connectors/overview

---

## Connection ID Discovery

Before using any connector in code, discover its Connection ID via PAC CLI:

```powershell
pwsh -NoProfile -Command "pac connection list"
```

This returns a table with `DisplayName`, `ConnectorId`, and `ConnectionId` columns. Copy the `ConnectionId` for use in your code.

---

## Tabular vs Non-Tabular Connectors

| Type | Requires | Example Connectors |
|------|----------|--------------------|
| **Tabular** | `-c` (connection) + `-d` (dataset) + `-t` (table) | SharePoint, Excel, Dataverse |
| **Non-tabular** | `-c` (connection) only | Office 365 Outlook, Teams, OneDrive |

```typescript
// Tabular connector (SharePoint)
const result = await context.connectors.SharePoint.getItems({
  connectionId: "-c <CONNECTION_ID>",
  dataset: "-d https://tenant.sharepoint.com/sites/MySite",
  table: "-t MyList"
});

// Non-tabular connector (Outlook)
const emails = await context.connectors.Office365Outlook.getEmails({
  connectionId: "-c <CONNECTION_ID>"
});
```

---

## Per-Connector Reference

### Dataverse

**Auto-generated TypeScript Models**

Use `pac modelgen generate` to produce typed entity models before writing code:

```bash
pac modelgen generate --entities account,contact,opportunity --output ./src/types/dataverse
```

Generated types enforce correct attribute names, option set values, and relationship references.

**Dependency Ordering (Tier 0 → Tier 2)**

When creating records with relationships, respect dependency tiers:

- **Tier 0** — No dependencies (e.g., `BusinessUnit`, `Currency`, `SystemUser`)
- **Tier 1** — Depends on Tier 0 (e.g., `Account`, `Team`, `Queue`)
- **Tier 2** — Depends on Tier 1 (e.g., `Contact`, `Opportunity`, `Lead`)

```typescript
// Always create in dependency order
await dataApi.createRow("businessunit", businessUnitData);   // Tier 0
await dataApi.createRow("account", accountData);              // Tier 1
await dataApi.createRow("contact", {                          // Tier 2
  ...contactData,
  "parentcustomerid_account@odata.bind": `/accounts(${accountId})`
});
```

**CRUD via dataApi**

```typescript
// Query
const accounts = await dataApi.queryTable(
  "accounts?$select=name,revenue&$filter=statecode eq 0&$top=50"
);

// Create
const newAccount = await dataApi.createRow("accounts", {
  name: "Contoso Ltd",
  revenue: 1000000
});

// Update
await dataApi.updateRow("accounts", accountId, { revenue: 2000000 });

// Delete
await dataApi.deleteRow("accounts", accountId);
```

---

### SharePoint

**Graph API Auth**

SharePoint connectors use OAuth via Microsoft Graph. The connector handles token refresh automatically — never store or refresh tokens manually.

**Site Discovery**

```typescript
// List available sites via connector dataset parameter
const siteDataset = "https://tenant.sharepoint.com/sites/MySite";
const lists = await context.connectors.SharePoint.getLists({
  connectionId: CONNECTION_ID,
  dataset: siteDataset
});
```

**Column Encoding Gotchas**

- Column internal names with spaces use `_x0020_` encoding
- Multi-value fields return arrays — handle accordingly
- Lookup fields return `{ Id, Value }` objects

```typescript
// Correct: use internal column name
const items = await context.connectors.SharePoint.getItems({
  connectionId: CONNECTION_ID,
  dataset: "https://tenant.sharepoint.com/sites/MySite",
  table: "ProjectTracker"
});

// Lookup: access .Value
const owner = item["Project_x0020_Owner"].Value;
```

---

### Excel (Excel Online Business)

**Service Class:** `ExcelOnlineBusinessService`

```typescript
// Add a row to a table in an Excel workbook stored in SharePoint/OneDrive
const response = await context.connectors.ExcelOnlineBusiness.addRowIntoTable({
  connectionId: CONNECTION_ID,
  source: "me",                                    // or "SharePoint site URL"
  drive: "OneDrive",
  file: "/Reports/SalesData.xlsx",
  table: "SalesTable",
  item: {
    Date: new Date().toISOString(),
    Revenue: 50000,
    Region: "West"
  }
});

// Read table data
const rows = await context.connectors.ExcelOnlineBusiness.getRows({
  connectionId: CONNECTION_ID,
  source: "me",
  drive: "OneDrive",
  file: "/Reports/SalesData.xlsx",
  table: "SalesTable"
});
```

---

### OneDrive

**List Folder Contents**

```typescript
const files = await context.connectors.OneDriveForBusiness.listFolder({
  connectionId: CONNECTION_ID,
  id: "root:/Documents/Reports:"
});

// File metadata fields: Name, Id, Size, LastModifiedDateTime, @microsoft.graph.downloadUrl
files.value.forEach(file => {
  console.log(file.Name, file.Size, file.LastModifiedDateTime);
});
```

**Binary File Handling (Base64)**

```typescript
// Download binary content — connector returns base64
const fileContent = await context.connectors.OneDriveForBusiness.getFileContent({
  connectionId: CONNECTION_ID,
  id: fileId
});

// Decode base64 if needed
const buffer = Buffer.from(fileContent, "base64");
```

---

### Office 365 (Outlook)

**Calendar Operations**

```typescript
// Get calendar events (ISO 8601 date format required)
const events = await context.connectors.Office365Outlook.getCalendarView({
  connectionId: CONNECTION_ID,
  calendarId: "Calendar",
  startDateTimeUtc: "2026-04-01T00:00:00Z",
  endDateTimeUtc: "2026-04-30T23:59:59Z"
});

// Create calendar event
await context.connectors.Office365Outlook.createEvent({
  connectionId: CONNECTION_ID,
  calendarId: "Calendar",
  subject: "Project Review",
  start: { dateTime: "2026-04-15T14:00:00", timeZone: "UTC" },
  end: { dateTime: "2026-04-15T15:00:00", timeZone: "UTC" },
  body: { contentType: "HTML", content: "<p>Q2 Project Review</p>" }
});
```

**Email Operations**

```typescript
// Send email
await context.connectors.Office365Outlook.sendEmailV2({
  connectionId: CONNECTION_ID,
  to: "recipient@contoso.com",
  subject: "Report Ready",
  body: "<h2>Your report is ready</h2><p>Please review attached data.</p>",
  isHtml: true
});

// Read emails
const inbox = await context.connectors.Office365Outlook.getEmailsV2({
  connectionId: CONNECTION_ID,
  folderPath: "Inbox",
  top: 25,
  fetchOnlyUnread: true
});

// Flag/unflag email
await context.connectors.Office365Outlook.flagEmail({
  connectionId: CONNECTION_ID,
  messageId: emailId,
  flag: { flagStatus: "flagged" }
});
```

**Contacts**

```typescript
// Get contacts
const contacts = await context.connectors.Office365Outlook.getContacts({
  connectionId: CONNECTION_ID,
  top: 100
});

// Create contact
await context.connectors.Office365Outlook.createContact({
  connectionId: CONNECTION_ID,
  givenName: "Jane",
  surname: "Doe",
  emailAddresses: [{ address: "jane.doe@contoso.com", name: "Jane Doe" }]
});
```

> **ISO 8601 Dates:** All date/time parameters must use ISO 8601 format (e.g., `2026-04-15T14:00:00Z`). Never pass JavaScript `Date` objects directly.

---

### Microsoft Teams

**Post Message to Conversation**

```typescript
// Post message via Flow bot to a Teams channel
await context.connectors.MicrosoftTeams.postMessageToConversation({
  connectionId: CONNECTION_ID,
  recipient: {
    groupId: "TEAM_ID",
    channelId: "CHANNEL_ID"
  },
  messageBody: "<h3>Build Status</h3><p>Deployment to <b>production</b> completed successfully.</p>",
  contentType: "html"       // "html" or "text"
});
```

**HTML Formatting**

Teams messages support a subset of HTML. Supported tags:
- `<b>`, `<i>`, `<u>`, `<s>` — inline formatting
- `<h1>`–`<h3>` — headings
- `<p>`, `<br>` — paragraphs
- `<ul>`, `<ol>`, `<li>` — lists
- `<a href="...">` — links
- `<img src="..." />` — images (publicly accessible URLs only)

**Flow Bot Delivery**

Messages posted via connector use the "Flow bot" identity. To send as a specific user, use the Delegated connection type and ensure the user has granted consent.

---

### Azure DevOps

**REST API Version:** Use `v7.2` for all endpoints.

**Work Item Query Language (WIQL)**

```typescript
// Run a WIQL query
const wiqlResponse = await context.connectors.AzureDevOps.executeQuery({
  connectionId: CONNECTION_ID,
  organization: "MyOrg",
  project: "MyProject",
  wiql: {
    query: "SELECT [System.Id],[System.Title],[System.State] FROM WorkItems WHERE [System.TeamProject] = @project AND [System.State] <> 'Closed' ORDER BY [System.ChangedDate] DESC"
  }
});

const workItemIds = wiqlResponse.workItems.map(wi => wi.id);
```

**CRITICAL: HttpRequest Parameter-to-Body Fix (3 Files)**

When using the Azure DevOps connector's generic `HttpRequest` action, parameters are NOT automatically moved to the request body. You must manually construct the body across 3 files:

1. **`connector-action.json`** — Define the action with body schema
2. **`flow-definition.json`** — Map parameters into `body` property explicitly
3. **`environment-config.json`** — Set API version header

```typescript
// WRONG — parameters left as query params (silently ignored for POST/PATCH)
await context.connectors.AzureDevOps.httpRequest({
  connectionId: CONNECTION_ID,
  method: "POST",
  uri: "/_apis/wit/workitems/$Task",
  title: "Fix bug",          // ❌ does NOT go into body
  state: "Active"            // ❌ does NOT go into body
});

// CORRECT — body constructed explicitly
await context.connectors.AzureDevOps.httpRequest({
  connectionId: CONNECTION_ID,
  method: "POST",
  uri: "/_apis/wit/workitems/$Task?api-version=7.2",
  headers: { "Content-Type": "application/json-patch+json" },
  body: JSON.stringify([     // ✅ body constructed manually
    { op: "add", path: "/fields/System.Title", value: "Fix bug" },
    { op: "add", path: "/fields/System.State", value: "Active" }
  ])
});
```

---

### Copilot Studio

**Reliable Sync Endpoint: `ExecuteCopilotAsyncV2`**

The only reliably synchronous endpoint for Copilot Studio invocation is `ExecuteCopilotAsyncV2`. Other endpoints may return before the agent completes processing.

```typescript
// Invoke Copilot agent and await full response
const copilotResponse = await context.connectors.CopilotStudio.executeCopilotAsyncV2({
  connectionId: CONNECTION_ID,
  agentId: "COPILOT_AGENT_ID",
  input: {
    text: "Summarize the top 5 open support tickets for this week",
    context: { userId: currentUserId }
  },
  timeout: 30000    // milliseconds — set to prevent silent timeout
});

// Response is a JSON array — parse accordingly
const messages: Array<{ type: string; text: string }> = JSON.parse(
  copilotResponse.output ?? "[]"
);

const agentReply = messages
  .filter(m => m.type === "message")
  .map(m => m.text)
  .join("\n");
```

**JSON Array Response Parsing**

Copilot Studio responses always arrive as a JSON array of activity objects. Always:
1. Parse `copilotResponse.output` as JSON
2. Filter by `type === "message"` to get text responses
3. Handle empty arrays (agent may return no messages on error)

---

## Generic Connector Fallback Pattern

When a connector does not have a specific typed action, use its generic HTTP passthrough:

```typescript
// Generic HTTP action (connector must support passthrough)
const response = await context.connectors[CONNECTOR_NAME].httpRequest({
  connectionId: CONNECTION_ID,
  method: "GET",
  uri: "/api/resource?$top=10",
  headers: {
    "Accept": "application/json",
    "api-version": "2024-01"
  }
});

const data = JSON.parse(response.body ?? "{}");
```

> **Fallback rule:** If no typed action exists, check the connector's OpenAPI spec (available in the Power Platform maker portal under Connectors → Custom Connectors) for the correct URI path and body schema.

---

## Summary: Connector Selection Guide

| Need | Connector | Key Action |
|------|-----------|------------|
| Dataverse CRUD | Built-in dataApi | `queryTable`, `createRow`, `updateRow` |
| SharePoint lists | SharePoint | `getItems`, `createItem` |
| Excel workbooks | ExcelOnlineBusiness | `addRowIntoTable`, `getRows` |
| OneDrive files | OneDriveForBusiness | `listFolder`, `getFileContent` |
| Outlook email/calendar | Office365Outlook | `sendEmailV2`, `createEvent` |
| Teams messaging | MicrosoftTeams | `postMessageToConversation` |
| Azure DevOps | AzureDevOps | `executeQuery`, `httpRequest` |
| Copilot agents | CopilotStudio | `executeCopilotAsyncV2` |
