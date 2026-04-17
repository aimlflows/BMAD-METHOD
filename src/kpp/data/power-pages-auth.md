# Power Pages Auth and Authorization

> CRITICAL: Client-side auth is UX only; server-side session cookies enforce access.

Reference: https://learn.microsoft.com/en-us/power-pages/security/authentication-overview

**Note:** Auth only works on deployed sites. Localhost cannot establish Power Pages session cookies — always test auth on a deployed environment.

---

## Entra ID Authentication Setup

### Login Endpoint

```
POST /Account/Login/ExternalLogin
```

The browser navigates to this endpoint to initiate the Entra ID OAuth flow. Power Pages handles the OIDC redirect, token exchange, and session cookie creation automatically.

### Anti-Forgery Token Required

All POST requests to Power Pages endpoints — including login — require the anti-forgery token:

```typescript
// Get token from meta tag
const antiForgeryToken = document
  .querySelector('meta[name="__RequestVerificationToken"]')
  ?.getAttribute('content') ?? '';

// Include in every mutating request
const response = await fetch('/Account/Login/ExternalLogin', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/x-www-form-urlencoded',
    '__RequestVerificationToken': antiForgeryToken,
    'X-Requested-With': 'XMLHttpRequest',
  },
  body: new URLSearchParams({
    __RequestVerificationToken: antiForgeryToken,
    provider: 'AzureAD',
    returnUrl: '/',
  }),
});
```

### Detect Authenticated State (Client-Side UX Only)

```typescript
// Check current user — UX gating only, server enforces real access
async function getCurrentUser(): Promise<{ id: string; name: string } | null> {
  try {
    const res = await fetch('/_api/activeuser', {
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
    });
    if (!res.ok) return null;
    return res.json();
  } catch {
    return null;
  }
}
```

---

## Site Settings for Auth

Manage via Dataverse `adx_sitesettings` entity.

| Setting Name | Required Value | Purpose |
|---|---|---|
| `Authentication/Registration/ProfileRedirectEnabled` | `false` | Prevent forced redirect to profile page after login |
| `Authentication/OpenIdConnect/AzureAD/Authority` | `https://login.microsoftonline.com/<tenant-id>` | Entra ID tenant |
| `Authentication/OpenIdConnect/AzureAD/ClientId` | `<app-registration-client-id>` | App registration |

```bash
# Disable profile redirect (required for SPA flows)
curl -X PATCH "https://{org}.crm.dynamics.com/api/data/v9.2/adx_sitesettings(<guid>)" \
  -H "Authorization: Bearer $DATAVERSE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"adx_value": "false"}'
```

---

## Web Roles

Web roles control what authenticated and anonymous users can access. Defined as Dataverse records in `adx_webroles`.

### Web Role YAML Format

```yaml
# .powerpages-site/web-roles/authenticated-user.yml
id: a1b2c3d4-e5f6-7890-abcd-ef1234567890   # UUID v4 — generate fresh per site
name: Authenticated Users
isAnonymous: false       # false = applies to logged-in users
isAuthenticated: true    # true = auto-assigned to all authenticated users
```

```yaml
# .powerpages-site/web-roles/anonymous-user.yml
id: b2c3d4e5-f6a7-8901-bcde-f12345678901   # UUID v4
name: Anonymous Users
isAnonymous: true        # true = auto-assigned to all unauthenticated visitors
isAuthenticated: false
```

### UUID v4 Generation

```bash
# PowerShell
[System.Guid]::NewGuid().ToString()

# Node.js
node -e "console.log(crypto.randomUUID())"

# Python
python -c "import uuid; print(uuid.uuid4())"
```

**Rule:** Generate a new UUID v4 for each role in each site. Do not reuse GUIDs across sites or environments.

**Rule:** One role per `isAnonymous`/`isAuthenticated` flag combination. Do not create multiple anonymous roles.

---

## Table Permissions

Table permissions define what operations web roles can perform on Dataverse tables.

### Scope Types

| Scope | Description | Typical Use |
|---|---|---|
| `Global` | All records in the table | Admin roles, reference data |
| `Contact` | Records where a contact lookup field points to the current user's contact | User-owned data |
| `Account` | Records linked to the current user's parent account | B2B portals |
| `Self` | Only the contact record that IS the current user | Profile page |
| `Parent` | Records accessible via a parent table permission | Child records (tasks under projects) |

### YAML Format

```yaml
# .powerpages-site/table-permissions/project-read.yml
id: c3d4e5f6-a7b8-9012-cdef-123456789012   # UUID v4
tableName: vit_project
access:
  read: true
  create: false
  write: false
  delete: false
  append: false      # Allow linking this record to another (outbound)
  appendTo: false    # Allow other records to link to this (inbound)
scope: Global
webRoles:
  - authenticated-user   # Reference by role name
```

```yaml
# .powerpages-site/table-permissions/task-parent.yml
id: d4e5f6a7-b8c9-0123-defa-234567890123
tableName: vit_task
access:
  read: true
  create: true
  write: true
  delete: false
  append: true       # Task can be linked to project
  appendTo: false
scope: Parent
parentTablePermission: project-read   # Must have read on parent
webRoles:
  - authenticated-user
```

### Append vs AppendTo

```
append:   Record can point TO another record    (outbound lookup)
appendTo: Other records can point TO this one   (inbound — parent side)
```

For a `vit_task` with a lookup to `vit_project`:
- Task needs `append: true` (task points to project)
- Project needs `appendTo: true` (project receives task references)

---

## Permission Audit Checklist

Run all 11 checks per table before considering permissions complete:

```
 1. Permission record EXISTS for this table
 2. Permission is ASSIGNED to at least one web role
 3. Scope is correct for the use case (Global/Contact/Account/Self/Parent)
 4. Read: true if UI displays records from this table
 5. Create: true if UI creates new records
 6. Write: true if UI updates existing records
 7. Delete: true if UI deletes records
 8. Append: true if this table has a lookup field pointing to another table
 9. AppendTo: true if other tables have lookup fields pointing to this table
10. Parent-chain: every Parent-scope permission has a valid parentTablePermission
11. $expand coverage: every table referenced in an $expand query has its OWN read permission
```

### Common 403 Cause: Missing $expand Read Permission

```typescript
// This query will 403 if vit_project does NOT have its own read permission,
// even if vit_task has a parent permission referencing projects.
const response = await fetch(
  `/api/data/v9.2/vit_tasks?$expand=vit_project($select=vit_name)`,
  { headers: { 'X-Requested-With': 'XMLHttpRequest' } }
);
// Fix: add a separate table permission for vit_project with read: true
```

---

## Framework-Specific Auth Patterns

### React: Auth Context

```tsx
// src/context/AuthContext.tsx
interface User { id: string; name: string; email: string }

const AuthContext = createContext<{ user: User | null; loading: boolean }>({
  user: null,
  loading: true,
});

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/_api/activeuser', { headers: { 'X-Requested-With': 'XMLHttpRequest' } })
      .then(r => r.ok ? r.json() : null)
      .then(setUser)
      .finally(() => setLoading(false));
  }, []);

  return <AuthContext.Provider value={{ user, loading }}>{children}</AuthContext.Provider>;
}

export const useAuth = () => useContext(AuthContext);
```

### Vue: Auth Composable

```typescript
// src/composables/useAuth.ts
import { ref, onMounted } from 'vue';

export function useAuth() {
  const user = ref<{ id: string; name: string } | null>(null);
  const loading = ref(true);

  onMounted(async () => {
    try {
      const res = await fetch('/_api/activeuser', {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
      });
      user.value = res.ok ? await res.json() : null;
    } finally {
      loading.value = false;
    }
  });

  return { user, loading };
}
```

### Angular: Auth Guard

```typescript
// src/app/core/guards/auth.guard.ts
import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { AuthService } from '../services/auth.service';
import { map, take } from 'rxjs';

export const authGuard: CanActivateFn = () => {
  const auth = inject(AuthService);
  const router = inject(Router);
  return auth.user$.pipe(
    take(1),
    map(user => user ? true : router.createUrlTree(['/login']))
  );
};
```

---

## Auth Flow Summary

```
1. User visits site → anonymous session (no cookie)
2. User clicks Login → browser navigates to /Account/Login/ExternalLogin
3. Power Pages redirects to Entra ID login page
4. User authenticates with Entra ID
5. Entra ID returns OIDC token to Power Pages callback
6. Power Pages creates encrypted session cookie
7. Browser stores cookie — all subsequent requests include it
8. Server-side: session cookie validated on every request
9. Client-side: /_api/activeuser returns current user info (UX only)
```

**Server enforces access at every step. Client-side checks are display logic only.**
