# Power Pages Patterns

> Tech stack versions change frequently — verify current versions on Microsoft Learn before starting any project.

Reference: https://learn.microsoft.com/en-us/power-pages/configure/code-sites-overview

## Site Types

### Code Sites (SPA)

Modern single-page applications built with React, Vue, Angular, or Astro. Managed via PAC CLI. Full control over frontend framework, routing, and build tooling.

**When to use:** Custom UX requirements, complex client-side interactivity, existing frontend teams, non-Microsoft design systems.

### Traditional Sites

Low-code sites built with the Power Pages design studio. Templates, liquid templates, portals metadata. No custom build pipeline.

**When to use:** Rapid prototyping, portal-style content sites, minimal custom code.

---

## PAC CLI Commands for Code Sites

### CRITICAL: Always Use `pac pages upload-code-site`

```bash
# CORRECT — upload code site (preserves metadata)
pac pages upload-code-site --site-id <site-id> --path ./dist

# WRONG — corrupts site metadata, do NOT use for code sites
# pac pages upload   ← NEVER use this for code sites
```

### List Sites

```bash
pac pages list
```

### Full Upload Workflow

```bash
# 1. Build the SPA
npm run build

# 2. Upload to Power Pages
pac pages upload-code-site --site-id <site-id> --path ./dist

# 3. Verify deployment
pac pages list
```

---

## Site Activation via Power Pages REST API

Provisioning a public URL requires the Power Pages Management API (not PAC CLI).

### Provision a New Site

```javascript
// POST to activate a site and select subdomain
const response = await fetch(
  `https://api.powerpages.microsoft.com/sites`,
  {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      subDomain: 'my-portal',
      websiteId: '<website-record-guid>',
    }),
  }
);
const { operationId } = await response.json();
```

### Poll Activation Status (5-Minute Timeout)

```javascript
const POLL_INTERVAL_MS = 10_000;
const TIMEOUT_MS = 5 * 60 * 1000;

async function waitForActivation(operationId, token) {
  const deadline = Date.now() + TIMEOUT_MS;
  while (Date.now() < deadline) {
    const res = await fetch(
      `https://api.powerpages.microsoft.com/operations/${operationId}`,
      { headers: { Authorization: `Bearer ${token}` } }
    );
    const { status, siteUrl } = await res.json();
    if (status === 'Succeeded') return siteUrl;
    if (status === 'Failed') throw new Error('Site activation failed');
    await new Promise(r => setTimeout(r, POLL_INTERVAL_MS));
  }
  throw new Error('Activation timed out after 5 minutes');
}
```

---

## Framework Conventions

### React

```
my-site/
├── src/
│   ├── components/        # Shared UI components
│   ├── pages/             # Route-level components
│   ├── hooks/             # Custom React hooks
│   ├── services/          # API call wrappers
│   ├── tokens/            # Design tokens (CSS variables)
│   └── main.tsx           # Entry point
├── public/
├── index.html
└── vite.config.ts
```

Design tokens as CSS custom properties:

```css
/* src/tokens/colors.css */
:root {
  --color-primary: #0078d4;
  --color-surface: #ffffff;
  --color-text: #201f1e;
}
```

Routing with React Router:

```tsx
// Client-side routing — all routes served from index.html
<BrowserRouter>
  <Routes>
    <Route path="/" element={<HomePage />} />
    <Route path="/profile" element={<ProfilePage />} />
    <Route path="*" element={<NotFoundPage />} />
  </Routes>
</BrowserRouter>
```

### Vue

```
my-site/
├── src/
│   ├── components/
│   ├── views/             # Route-level components
│   ├── composables/       # Vue composables (useAuth, useApi)
│   ├── stores/            # Pinia stores
│   ├── assets/tokens/     # Design tokens
│   └── main.ts
├── index.html
└── vite.config.ts
```

### Angular

```
my-site/
├── src/
│   ├── app/
│   │   ├── core/          # Singleton services, guards
│   │   ├── shared/        # Shared components/pipes
│   │   ├── features/      # Feature modules
│   │   └── app.routes.ts
│   ├── styles/
│   │   └── tokens.scss    # Design tokens as SCSS variables
│   └── main.ts
```

### Astro

```
my-site/
├── src/
│   ├── components/        # .astro components
│   ├── layouts/
│   ├── pages/             # File-based routing
│   └── styles/tokens.css
├── astro.config.mjs
└── package.json
```

---

## Site Settings via Dataverse OData API

Site settings are stored in the `adx_sitesettings` Dataverse entity.

```bash
# Read a site setting
curl "https://{org}.crm.dynamics.com/api/data/v9.2/adx_sitesettings?\$filter=adx_name eq 'Authentication/Registration/ProfileRedirectEnabled'" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN"

# Update a site setting
curl -X PATCH "https://{org}.crm.dynamics.com/api/data/v9.2/adx_sitesettings(<guid>)" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"adx_value": "false"}'
```

---

## `.powerpages-site` Directory Structure

```
.powerpages-site/
├── site.yml                    # Site metadata (id, name, subdomain)
├── server-logic/               # Server-side JS endpoints (must deploy first)
│   └── api/
│       └── my-endpoint/
│           ├── get.js
│           └── get.yml
├── web-files/                  # Static file uploads
└── content-snippets/           # Reusable content fragments
```

---

## Cloud Flow Consumer Pattern

Power Pages code sites can trigger Power Automate cloud flows via a special consumer pattern.

### `.cloudflowconsumer.yml` Configuration

```yaml
# .powerpages-site/cloud-flow-consumers/send-notification.cloudflowconsumer.yml
name: send-notification
displayName: Send Notification Flow
flowId: <power-automate-flow-guid>
environmentId: <environment-guid>
```

### Calling a Cloud Flow from Frontend

```typescript
// CRITICAL: double-stringified payload required by the consumer pattern
async function triggerFlow(data: Record<string, unknown>): Promise<void> {
  // 1. Get anti-forgery token from the page meta tag
  const antiForgeryToken = document
    .querySelector('meta[name="__RequestVerificationToken"]')
    ?.getAttribute('content') ?? '';

  // 2. Wrap payload with double-stringify
  const body = JSON.stringify({
    eventData: JSON.stringify(data),  // ← double-stringify is required
  });

  const response = await fetch('/_api/cloudflow/v1.0/trigger/send-notification', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      '__RequestVerificationToken': antiForgeryToken,
      'X-Requested-With': 'XMLHttpRequest',   // ← required header
    },
    body,
  });

  if (!response.ok) {
    throw new Error(`Flow trigger failed: ${response.status}`);
  }
}
```

### Anti-Forgery Token Sources

```typescript
// Option 1: Meta tag (preferred for SPAs)
const token = document.querySelector('meta[name="__RequestVerificationToken"]')
  ?.getAttribute('content') ?? '';

// Option 2: Hidden input (traditional forms)
const token = (document.querySelector('input[name="__RequestVerificationToken"]') as HTMLInputElement)
  ?.value ?? '';
```

---

## Sample Data Loading

When loading related parent-child records, always insert in dependency order.

### Insertion Order Rule

```
1. Independent lookup/option set values
2. Parent entity records
3. Child entity records (reference parent by @odata.bind)
4. Junction/many-to-many records last
```

### Contextual Data Generation

```typescript
// Generate contextual sample data — use realistic values, not "Test Record 1"
const sampleProjects = [
  {
    name: 'Website Redesign',
    description: 'Modernize the public-facing site',
    status: 'In Progress',
  },
  {
    name: 'Mobile App MVP',
    description: 'Launch iOS and Android app',
    status: 'Planning',
  },
];

// Insert parent first
for (const project of sampleProjects) {
  const { id: projectId } = await createRecord('vit_projects', project);

  // Insert children referencing parent
  await createRecord('vit_tasks', {
    vit_name: `Kickoff — ${project.name}`,
    'vit_project@odata.bind': `/vit_projects(${projectId})`,
  });
}
```

---

## Integration Decision Framework

| Requirement | Use | Reason |
|---|---|---|
| Read Dataverse data in browser | **Web API** | Direct OData, low latency |
| Write Dataverse data with no business logic | **Web API** | Simple PATCH/POST |
| Write with validation + side effects | **Server Logic** | Validate AND write in one call |
| Trigger external service (email, Teams, SAP) | **Cloud Flow** | Connector ecosystem |
| Long-running async operation | **Cloud Flow** | Built-in retry, timeout |
| Transform/aggregate data server-side | **Server Logic** | Avoid exposing raw OData |
| Auth-gated file download | **Server Logic** | Session enforced server-side |
| Real-time events | **Cloud Flow** (webhook out) | No WebSocket support |

---

## Secure Action Principle

**Writes that involve business rules must validate AND execute server-side in a single call.**

```
WRONG:
  Frontend validates → Frontend writes to Dataverse Web API

CORRECT:
  Frontend calls Server Logic endpoint →
    Server Logic validates →
    Server Logic writes to Dataverse →
    Returns result
```

Never split validation and write across client/server — the client-side check can be bypassed.
