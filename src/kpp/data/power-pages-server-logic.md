# Power Pages Server-Side Logic

Reference: https://learn.microsoft.com/en-us/power-pages/configure/server-side-scripting

---

## Sandboxed Runtime Constraints

Server-side JS runs in a **heavily sandboxed** V8 environment. Understand the limits before writing any code.

### Available Functions (5 Only)

| Function | HTTP Method | Use For |
|---|---|---|
| `get(url, headers)` | GET | Read from Dataverse Web API or external REST |
| `post(url, body, headers)` | POST | Create records, trigger flows |
| `put(url, body, headers)` | PUT | Full record replacement |
| `patch(url, body, headers)` | PATCH | Partial record update |
| `del(url, headers)` | DELETE | Delete records |

**All 5 functions are synchronous and return strings.** Parse the string with `JSON.parse()`.

### What Is NOT Available

```
No browser APIs:   window, document, fetch, XMLHttpRequest, localStorage
No Node.js APIs:   fs, path, process, require, Buffer (unless built-in)
No npm packages:   No node_modules, no import from npm
No async/await:    Runtime is synchronous only
No ES modules:     Use var/let/const, no import/export
ECMAScript 2023:   Arrow functions, destructuring, spread, optional chaining OK
```

---

## Mandatory Patterns

### Try/Catch + Server.Logger

Every endpoint MUST wrap its logic in try/catch and log errors via `Server.Logger`.

```javascript
// get.js — minimal compliant endpoint
try {
  var result = get(
    'https://{org}.crm.dynamics.com/api/data/v9.2/vit_projects?$select=vit_name',
    { Authorization: 'Bearer ' + environmentVariables['DATAVERSE_TOKEN'] }
  );
  var records = JSON.parse(result);
  return JSON.stringify({ success: true, data: records.value });
} catch (err) {
  Server.Logger.error('Error in get-projects: ' + err.message);
  return JSON.stringify({ success: false, error: 'Internal server error' });
}
```

### Return Format Convention

Always return a JSON string. Callers `JSON.parse()` the response.

```javascript
// Success
return JSON.stringify({ success: true, data: payload });

// Error
return JSON.stringify({ success: false, error: 'Descriptive message' });
```

---

## Secrets Management

### Azure Key Vault (Preferred)

```javascript
// Reference a secret from Key Vault — resolved at runtime by the platform
var apiKey = environmentVariables['MY_API_KEY'];  // Populated from Key Vault reference
```

Configure Key Vault references in the Power Pages admin center:
- Settings > Environment variables > Add Key Vault reference
- Variable name maps to the key used in `environmentVariables[...]`

### Environment Variables (Simple Secrets)

```javascript
// Direct environment variable (set in Power Pages admin center)
var serviceUrl = environmentVariables['EXTERNAL_SERVICE_URL'];
var token = environmentVariables['SERVICE_TOKEN'];
```

**Never hardcode secrets in endpoint files.** Files are stored in Dataverse — treat them as source-controlled.

---

## CRITICAL: Validate AND Write in One Call

**Never split validation and write across client and server.**

```javascript
// WRONG — client validates, then writes directly to Web API
// An attacker can skip the client validation step entirely.
// frontend: if (isValid(data)) { webApiPost('/vit_orders', data); }

// CORRECT — server validates and writes atomically
// post.js
try {
  var body = JSON.parse(parameters.body);          // Parse incoming request body

  // 1. Validate server-side
  if (!body.customerId || !body.amount) {
    return JSON.stringify({ success: false, error: 'Missing required fields' });
  }
  if (body.amount <= 0) {
    return JSON.stringify({ success: false, error: 'Amount must be positive' });
  }

  // 2. Write to Dataverse server-side — in the same call
  var createResult = post(
    'https://{org}.crm.dynamics.com/api/data/v9.2/vit_orders',
    JSON.stringify({
      vit_customerid: body.customerId,
      vit_amount: body.amount,
    }),
    {
      Authorization: 'Bearer ' + environmentVariables['DATAVERSE_TOKEN'],
      'Content-Type': 'application/json',
      Prefer: 'return=representation',
    }
  );

  var order = JSON.parse(createResult);
  return JSON.stringify({ success: true, orderId: order.vit_orderid });

} catch (err) {
  Server.Logger.error('Order creation failed: ' + err.message);
  return JSON.stringify({ success: false, error: 'Internal server error' });
}
```

---

## YAML Endpoint Configuration

Each endpoint requires a YAML configuration file alongside the JS file.

### GET Endpoint

```yaml
# .powerpages-site/server-logic/api/get-projects/get.yml
name: get-projects
displayName: Get Projects
description: Returns all projects visible to the current user
method: GET
enabled: true
allowAnonymous: false   # Requires authenticated session
```

### POST Endpoint

```yaml
# .powerpages-site/server-logic/api/create-order/post.yml
name: create-order
displayName: Create Order
description: Validates and creates an order record
method: POST
enabled: true
allowAnonymous: false
```

### Directory Structure

```
.powerpages-site/
└── server-logic/
    └── api/
        ├── get-projects/
        │   ├── get.js
        │   └── get.yml
        ├── create-order/
        │   ├── post.js
        │   └── post.yml
        └── update-status/
            ├── patch.js
            └── patch.yml
```

**Prerequisite:** The `.powerpages-site/server-logic/` directory is only created after the site has been deployed at least once via `pac pages upload-code-site`. You cannot create this directory manually before first deployment.

---

## Frontend Integration Patterns

### Calling a Server Logic Endpoint

```typescript
// services/serverLogic.ts

const antiForgeryToken = (): string =>
  document.querySelector('meta[name="__RequestVerificationToken"]')
    ?.getAttribute('content') ?? '';

// GET endpoint
async function getProjects(): Promise<Project[]> {
  const res = await fetch('/_api/serverlogic/api/get-projects', {
    headers: { 'X-Requested-With': 'XMLHttpRequest' },
  });
  if (!res.ok) throw new Error(`Server logic error: ${res.status}`);
  const { success, data, error } = await res.json();
  if (!success) throw new Error(error);
  return data;
}

// POST endpoint
async function createOrder(payload: OrderInput): Promise<{ orderId: string }> {
  const res = await fetch('/_api/serverlogic/api/create-order', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      '__RequestVerificationToken': antiForgeryToken(),
      'X-Requested-With': 'XMLHttpRequest',
    },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Server logic error: ${res.status}`);
  const { success, orderId, error } = await res.json();
  if (!success) throw new Error(error);
  return { orderId };
}
```

### React Hook Pattern

```tsx
// hooks/useCreateOrder.ts
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { createOrder } from '../services/serverLogic';

export function useCreateOrder() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: createOrder,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['orders'] });
    },
  });
}
```

---

## Accessing Request Context

```javascript
// Available in all endpoint scripts

// Query string parameters (GET)
var projectId = parameters.projectId;   // ?projectId=abc

// Request body (POST/PATCH)
var body = JSON.parse(parameters.body);

// Current user (authenticated endpoints only)
var userId = user.id;
var userEmail = user.email;
var contactId = user.contactId;        // Dataverse contact GUID

// Request headers (for debugging — avoid logging sensitive headers)
Server.Logger.log('Request from user: ' + user.email);
```

---

## Reading from Dataverse

```javascript
// Fetch a single record by id
try {
  var projectId = parameters.id;
  if (!projectId) {
    return JSON.stringify({ success: false, error: 'id parameter required' });
  }

  var result = get(
    'https://{org}.crm.dynamics.com/api/data/v9.2/vit_projects(' + projectId + ')' +
    '?$select=vit_name,vit_status&$expand=vit_tasks($select=vit_name,vit_done)',
    {
      Authorization: 'Bearer ' + environmentVariables['DATAVERSE_TOKEN'],
      Accept: 'application/json',
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
    }
  );

  var project = JSON.parse(result);
  return JSON.stringify({ success: true, data: project });

} catch (err) {
  Server.Logger.error('get-project error: ' + err.message);
  return JSON.stringify({ success: false, error: 'Internal server error' });
}
```

---

## Updating a Record

```javascript
// patch.js — update a record's status
try {
  var body = JSON.parse(parameters.body);
  if (!body.id || !body.status) {
    return JSON.stringify({ success: false, error: 'id and status required' });
  }

  patch(
    'https://{org}.crm.dynamics.com/api/data/v9.2/vit_projects(' + body.id + ')',
    JSON.stringify({ vit_status: body.status }),
    {
      Authorization: 'Bearer ' + environmentVariables['DATAVERSE_TOKEN'],
      'Content-Type': 'application/json',
      'If-Match': '*',    // Prevent lost updates
    }
  );

  return JSON.stringify({ success: true });

} catch (err) {
  Server.Logger.error('update-status error: ' + err.message);
  return JSON.stringify({ success: false, error: 'Internal server error' });
}
```

---

## Deployment Workflow

```bash
# 1. Ensure site has been deployed at least once (creates server-logic dir)
pac pages upload-code-site --site-id <site-id> --path ./dist

# 2. Add/edit server logic files
# .powerpages-site/server-logic/api/my-endpoint/get.js
# .powerpages-site/server-logic/api/my-endpoint/get.yml

# 3. Re-upload with server logic included
pac pages upload-code-site --site-id <site-id> --path ./dist

# 4. Verify endpoint is reachable
curl -s "https://<subdomain>.powerappsportals.com/_api/serverlogic/api/my-endpoint" \
  -H "X-Requested-With: XMLHttpRequest"
```
