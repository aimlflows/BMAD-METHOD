# Generative Pages (GenUX) Patterns

## Overview

Generative pages (genux) are custom React-based pages embedded directly in model-driven Power Apps. They run inside the platform iframe with access to Xrm APIs, Dataverse data, and Fluent UI V9 components.

Reference: https://learn.microsoft.com/en-us/power-apps/maker/model-driven-apps/page-genux-overview

---

## Stack

| Technology | Version | Notes |
|------------|---------|-------|
| React | 17 | Platform-provided — do NOT import separately |
| Fluent UI | V9 (`@fluentui/react-components`) | Use V9 only — V8 APIs do not exist |
| TypeScript | 4.x+ | Strict mode recommended |
| Bundler | Single `.tsx` file | Entire page in one file |

> **Single-file constraint:** Each generative page is a single `.tsx` file. Do not split into multiple files or import local modules.

---

## PAC CLI Workflow

### Step 1: Generate RuntimeTypes

**CRITICAL: Always generate RuntimeTypes BEFORE writing any code.** RuntimeTypes provide the typed schema for all Dataverse entities you will use.

```bash
pac model genpage generate-types \
  --entities account,contact,opportunity,task \
  --output ./src/types/RuntimeTypes.ts \
  --environment https://myorg.crm.dynamics.com
```

This generates typed interfaces and metadata for each entity, including:
- Attribute names and types
- Option set values
- Relationship definitions
- Entity logical names

### Step 2: Upload the Page

**For new pages** (first upload — also registers in sitemap):

```bash
pac model genpage upload \
  --path ./src/MyDashboard.tsx \
  --add-to-sitemap \
  --title "My Dashboard" \
  --environment https://myorg.crm.dynamics.com
```

**For updates** to an existing page:

```bash
pac model genpage upload \
  --path ./src/MyDashboard.tsx \
  --page-id <PAGE_GUID> \
  --environment https://myorg.crm.dynamics.com
```

> Find the `--page-id` in the maker portal under Pages, or from the initial upload response.

---

## Fluent UI V9 Patterns

### Styles with makeStyles + tokens

```typescript
import { makeStyles, tokens } from "@fluentui/react-components";

const useStyles = makeStyles({
  container: {
    display: "flex",
    flexDirection: "column",
    gap: tokens.spacingVerticalM,
    padding: tokens.spacingHorizontalL,
    backgroundColor: tokens.colorNeutralBackground1,
  },
  header: {
    fontSize: tokens.fontSizeBase600,
    fontWeight: tokens.fontWeightSemibold,
    color: tokens.colorNeutralForeground1,
  },
  card: {
    borderRadius: tokens.borderRadiusMedium,
    boxShadow: tokens.shadow4,
    padding: tokens.spacingVerticalM,
  },
});
```

> **Do NOT use `createTheme` or `useTheme`** — these APIs do not exist in Fluent UI V9. Use `tokens` for all design values.

### DataGrid with createTableColumn

```typescript
import {
  DataGrid,
  DataGridHeader,
  DataGridHeaderCell,
  DataGridBody,
  DataGridRow,
  DataGridCell,
  createTableColumn,
  TableCellLayout,
} from "@fluentui/react-components";

interface AccountRow {
  id: string;
  name: string;
  revenue: number;
  status: string;
}

const columns = [
  createTableColumn<AccountRow>({
    columnId: "name",
    compare: (a, b) => a.name.localeCompare(b.name),
    renderHeaderCell: () => "Account Name",
    renderCell: (item) => (
      <TableCellLayout>{item.name}</TableCellLayout>
    ),
  }),
  createTableColumn<AccountRow>({
    columnId: "revenue",
    compare: (a, b) => a.revenue - b.revenue,
    renderHeaderCell: () => "Revenue",
    renderCell: (item) => (
      <TableCellLayout>
        {new Intl.NumberFormat("en-US", {
          style: "currency",
          currency: "USD",
        }).format(item.revenue)}
      </TableCellLayout>
    ),
  }),
];

function AccountTable({ items }: { items: AccountRow[] }) {
  return (
    <DataGrid items={items} columns={columns} sortable>
      <DataGridHeader>
        <DataGridRow>
          {({ renderHeaderCell }) => (
            <DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>
          )}
        </DataGridRow>
      </DataGridHeader>
      <DataGridBody<AccountRow>>
        {({ item, rowId }) => (
          <DataGridRow<AccountRow> key={rowId}>
            {({ renderCell }) => (
              <DataGridCell>{renderCell(item)}</DataGridCell>
            )}
          </DataGridRow>
        )}
      </DataGridBody>
    </DataGrid>
  );
}
```

### Responsive Flexbox Layout

Support 320px (mobile) to 1440px (desktop) breakpoints:

```typescript
const useStyles = makeStyles({
  layout: {
    display: "flex",
    flexWrap: "wrap",
    gap: tokens.spacingHorizontalM,

    // Mobile first (320px+)
    flexDirection: "column",

    // Tablet (768px+) — use CSS media via Griffel
    "@media (min-width: 768px)": {
      flexDirection: "row",
    },
  },
  column: {
    flex: "1 1 280px",       // grow, shrink, min-width
    minWidth: "280px",
    maxWidth: "480px",

    "@media (min-width: 1440px)": {
      maxWidth: "360px",
    },
  },
});
```

---

## Dark Mode: Two-Div Pattern

Use the two-div pattern to support dark mode without `createTheme`:

```typescript
import { webLightTheme, webDarkTheme, FluentProvider } from "@fluentui/react-components";

function App({ context }: { context: ComponentFramework.Context<IInputs> }) {
  // Detect dark mode from Xrm
  const isDark =
    (Xrm.Utility?.getGlobalContext()?.getCurrentTheme?.() ?? "default") === "dark";

  return (
    // Outer div: CSS custom properties for non-Fluent elements
    <div
      style={{
        "--bg": isDark ? "#1b1b1b" : "#ffffff",
        "--text": isDark ? "#ffffff" : "#000000",
        colorScheme: isDark ? "dark" : "light",
      } as React.CSSProperties}
    >
      {/* Inner: Fluent UI theme provider */}
      <FluentProvider theme={isDark ? webDarkTheme : webLightTheme}>
        <MainContent />
      </FluentProvider>
    </div>
  );
}
```

---

## Navigation

Use `Xrm.Navigation.navigateTo` for all navigation. Never import or use React Router.

```typescript
// Navigate to an entity form
await Xrm.Navigation.navigateTo(
  {
    pageType: "entityrecord",
    entityName: "account",
    entityId: accountId,
  },
  { target: 1 }   // 1 = inline | 2 = dialog
);

// Navigate to a model-driven app page (custom page)
await Xrm.Navigation.navigateTo(
  {
    pageType: "custom",
    name: "my_custom_page",          // logical name of the custom page
    entityName: "account",
    entityId: accountId,
  },
  { target: 2 }
);

// Navigate to a dashboard
await Xrm.Navigation.navigateTo({
  pageType: "dashboard",
  navigationPath: [{ pageType: "dashboard" }],
});

// Open URL in new tab
Xrm.Navigation.openUrl("https://portal.contoso.com/tickets");
```

> **No React Router:** Generative pages are single-page components embedded in the model-driven shell. React Router's history manipulation conflicts with the platform navigation model.

---

## Data API

Use the typed `dataApi` (from RuntimeTypes) for all Dataverse operations.

### Query Records

```typescript
import { RuntimeTypes } from "./RuntimeTypes";  // generated types

// Strongly typed query
const accounts = await dataApi.queryTable<RuntimeTypes.account>(
  "accounts?$select=name,revenue,statecode&$filter=statecode eq 0&$orderby=revenue desc&$top=25"
);

// Access typed results
accounts.entities.forEach((account) => {
  console.log(account.name, account.revenue);
});
```

### Create Record

```typescript
const newAccount: Partial<RuntimeTypes.account> = {
  name: "Contoso Ltd",
  revenue: 1_000_000,
  industrycode: 6,      // option set value from RuntimeTypes
};

const created = await dataApi.createRow("accounts", newAccount);
console.log("Created account ID:", created.id);
```

### Update Record

```typescript
await dataApi.updateRow("accounts", accountId, {
  revenue: 2_000_000,
  description: "Updated via genux page",
});
```

### Full CRUD Example

```typescript
async function manageAccount(accountId: string) {
  // Read
  const account = await dataApi.queryTable<RuntimeTypes.account>(
    `accounts(${accountId})?$select=name,revenue,statecode`
  );

  // Update
  await dataApi.updateRow("accounts", accountId, {
    revenue: account.entities[0].revenue * 1.1,
  });

  // Delete (use with caution)
  // await dataApi.deleteRow("accounts", accountId);
}
```

---

## Localization

Detect the user's language for localized display:

```typescript
function getLanguageId(): number {
  return Xrm.Utility?.getGlobalContext()?.userSettings?.languageId ?? 1033; // default English
}

const languageId = getLanguageId();
const isRTL = [1025, 1037, 1065, 1068].includes(languageId); // Arabic, Hebrew, Farsi, Azerbaijani

// Apply RTL direction
const containerStyle: React.CSSProperties = {
  direction: isRTL ? "rtl" : "ltr",
  textAlign: isRTL ? "right" : "left",
};
```

**RTL Support**

Fluent UI V9 components support RTL automatically when `dir="rtl"` is set on a parent element. Combine with the two-div pattern:

```typescript
<div dir={isRTL ? "rtl" : "ltr"} style={containerStyle}>
  <FluentProvider theme={isDark ? webDarkTheme : webLightTheme} dir={isRTL ? "rtl" : "ltr"}>
    <MainContent />
  </FluentProvider>
</div>
```

---

## Charts: D3.js Only

Use D3.js for all data visualizations. Do not use Chart.js, Recharts, or other charting libraries — D3 is the only library guaranteed to be available in the genux runtime.

```typescript
import * as d3 from "d3";
import { useEffect, useRef } from "react";

interface BarChartProps {
  data: Array<{ label: string; value: number }>;
  width?: number;
  height?: number;
}

function RevenueBarChart({ data, width = 600, height = 300 }: BarChartProps) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current || data.length === 0) return;

    const margin = { top: 20, right: 20, bottom: 40, left: 60 };
    const innerWidth = width - margin.left - margin.right;
    const innerHeight = height - margin.top - margin.bottom;

    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const g = svg
      .append("g")
      .attr("transform", `translate(${margin.left},${margin.top})`);

    const x = d3.scaleBand()
      .domain(data.map((d) => d.label))
      .range([0, innerWidth])
      .padding(0.2);

    const y = d3.scaleLinear()
      .domain([0, d3.max(data, (d) => d.value) ?? 0])
      .nice()
      .range([innerHeight, 0]);

    g.append("g")
      .attr("transform", `translate(0,${innerHeight})`)
      .call(d3.axisBottom(x));

    g.append("g").call(d3.axisLeft(y));

    g.selectAll("rect")
      .data(data)
      .join("rect")
      .attr("x", (d) => x(d.label) ?? 0)
      .attr("y", (d) => y(d.value))
      .attr("width", x.bandwidth())
      .attr("height", (d) => innerHeight - y(d.value))
      .attr("fill", "#2563EB");
  }, [data, width, height]);

  return <svg ref={svgRef} width={width} height={height} />;
}
```

---

## Caching Pattern

Cache entity data in `window` to avoid redundant queries on re-renders:

```typescript
// Cache key convention: window.__pp<EntityNamePascalCase>Cache
const CACHE_KEY = "__ppAccountCache" as keyof Window;
const CACHE_TTL_MS = 5 * 60 * 1000; // 5 minutes

interface CacheEntry<T> {
  data: T;
  timestamp: number;
}

async function getAccountsCached(): Promise<RuntimeTypes.account[]> {
  const cached = (window as any)[CACHE_KEY] as CacheEntry<RuntimeTypes.account[]> | undefined;

  if (cached && Date.now() - cached.timestamp < CACHE_TTL_MS) {
    return cached.data;
  }

  const result = await dataApi.queryTable<RuntimeTypes.account>(
    "accounts?$select=name,revenue,statecode&$filter=statecode eq 0"
  );

  (window as any)[CACHE_KEY] = {
    data: result.entities,
    timestamp: Date.now(),
  };

  return result.entities;
}

// Invalidate cache after mutations
function invalidateAccountCache() {
  delete (window as any)[CACHE_KEY];
}
```

---

## Date Pickers

Use the compatibility packages for date and time pickers:

```typescript
import { DatePicker } from "@fluentui/react-datepicker-compat";
import { TimePicker } from "@fluentui/react-timepicker-compat";
```

```tsx
import { DatePicker } from "@fluentui/react-datepicker-compat";
import { TimePicker } from "@fluentui/react-timepicker-compat";
import { useState } from "react";

function MeetingScheduler() {
  const [date, setDate] = useState<Date | null>(null);
  const [time, setTime] = useState<string | null>(null);

  return (
    <div style={{ display: "flex", gap: 16 }}>
      <DatePicker
        placeholder="Select date"
        value={date}
        onSelectDate={(d) => setDate(d ?? null)}
      />
      <TimePicker
        placeholder="Select time"
        selectedTime={time}
        onTimeChange={(_, data) => setTime(data.selectedTime ?? null)}
        increment={15}    // 15-minute increments
      />
    </div>
  );
}
```

---

## No-Go's (Critical Constraints)

| Pattern | Why It Fails | Alternative |
|---------|-------------|-------------|
| `import { BrowserRouter }` from react-router-dom | Conflicts with platform navigation | `Xrm.Navigation.navigateTo` |
| `createTheme()` | Does not exist in Fluent UI V9 | `makeStyles` + `tokens` |
| `useTheme()` | Does not exist in Fluent UI V9 | `tokens` directly |
| Multiple `.tsx` files | Runtime only loads one file | Single-file page |
| Placeholder CRUD (no actual data) | Pages must use real Dataverse data | `dataApi.queryTable` |
| `import React from 'react'` | React 17 is platform-provided | Use JSX transform (no import needed) |
| Direct Fetch/XMLHttpRequest | Blocked in sandbox | Dataverse dataApi or connectors |
| Chart.js / Recharts | Not available in runtime | D3.js only |

---

## Complete Page Template

```typescript
// MyDashboard.tsx — single-file generative page

import { makeStyles, tokens, DataGrid, createTableColumn, DataGridHeader, DataGridHeaderCell, DataGridBody, DataGridRow, DataGridCell, TableCellLayout, FluentProvider, webLightTheme, webDarkTheme } from "@fluentui/react-components";
import { DatePicker } from "@fluentui/react-datepicker-compat";
import * as d3 from "d3";
import { useState, useEffect, useRef } from "react";

// Import generated RuntimeTypes (run: pac model genpage generate-types first)
// import { RuntimeTypes } from "./RuntimeTypes";

const useStyles = makeStyles({
  page: {
    display: "flex",
    flexDirection: "column",
    gap: tokens.spacingVerticalL,
    padding: tokens.spacingHorizontalXL,
    minHeight: "100vh",
    backgroundColor: tokens.colorNeutralBackground2,
  },
  header: {
    fontSize: tokens.fontSizeBase700,
    fontWeight: tokens.fontWeightBold,
    color: tokens.colorNeutralForeground1,
  },
});

function DashboardContent() {
  const styles = useStyles();
  const [accounts, setAccounts] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const result = await dataApi.queryTable(
          "accounts?$select=name,revenue,statecode&$filter=statecode eq 0&$top=10"
        );
        setAccounts(result.entities);
      } finally {
        setIsLoading(false);
      }
    }
    load();
  }, []);

  const handleRowClick = async (accountId: string) => {
    await Xrm.Navigation.navigateTo(
      { pageType: "entityrecord", entityName: "account", entityId: accountId },
      { target: 2 }
    );
  };

  return (
    <div className={styles.page}>
      <h1 className={styles.header}>Account Dashboard</h1>
      {isLoading ? (
        <span>Loading...</span>
      ) : (
        <span>{accounts.length} accounts loaded</span>
      )}
    </div>
  );
}

// Root export — platform calls this
export default function App() {
  const isDark =
    (Xrm.Utility?.getGlobalContext()?.getCurrentTheme?.() ?? "default") === "dark";

  const languageId = Xrm.Utility?.getGlobalContext()?.userSettings?.languageId ?? 1033;
  const isRTL = [1025, 1037, 1065, 1068].includes(languageId);

  return (
    <div
      dir={isRTL ? "rtl" : "ltr"}
      style={{
        colorScheme: isDark ? "dark" : "light",
        minHeight: "100vh",
      }}
    >
      <FluentProvider
        theme={isDark ? webDarkTheme : webLightTheme}
        dir={isRTL ? "rtl" : "ltr"}
      >
        <DashboardContent />
      </FluentProvider>
    </div>
  );
}
```
