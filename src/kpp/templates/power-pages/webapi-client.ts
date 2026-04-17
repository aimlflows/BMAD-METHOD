/**
 * webapi-client.ts — Typed Web API client for Power Pages
 *
 * Reference:
 * https://learn.microsoft.com/en-us/power-pages/configure/web-api-http-requests-handle-errors
 *
 * Usage: Copy into your Power Pages site's web files and import as needed.
 * The Web API is only available in the browser context of a Power Pages site.
 */

const API_BASE = '/_api';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

export interface ODataQueryOptions {
  $select?: string[];
  $filter?: string;
  $expand?: string;
  $orderby?: string;
  $top?: number;
}

export interface ODataListResponse<T> {
  value: T[];
  '@odata.context'?: string;
  '@odata.nextLink'?: string;
}

// ---------------------------------------------------------------------------
// Internal helpers
// ---------------------------------------------------------------------------

/**
 * Reads the anti-forgery token injected by Power Pages into the DOM.
 * Power Pages sets this on every page load — required for POST/PATCH/DELETE.
 */
function getAntiForgeryToken(): string {
  const tokenInput = document.querySelector<HTMLInputElement>(
    'input[name="__RequestVerificationToken"]'
  );
  if (!tokenInput?.value) {
    throw new Error(
      'Anti-forgery token not found. Ensure you are running inside a Power Pages site.'
    );
  }
  return tokenInput.value;
}

/**
 * Converts an ODataQueryOptions object into a URL query string.
 * Only includes keys that are present and non-empty.
 */
function buildQueryString(options: ODataQueryOptions): string {
  const params = new URLSearchParams();

  if (options.$select && options.$select.length > 0) {
    params.set('$select', options.$select.join(','));
  }
  if (options.$filter) {
    params.set('$filter', options.$filter);
  }
  if (options.$expand) {
    params.set('$expand', options.$expand);
  }
  if (options.$orderby) {
    params.set('$orderby', options.$orderby);
  }
  if (options.$top !== undefined) {
    params.set('$top', String(options.$top));
  }

  const qs = params.toString();
  return qs ? `?${qs}` : '';
}

/**
 * Centralised response handler.
 * On non-OK responses, extracts the OData error message when available.
 */
async function handleResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    // 204 No Content (DELETE / PATCH) returns an empty body
    if (response.status === 204) {
      return undefined as unknown as T;
    }
    return (await response.json()) as T;
  }

  let errorMessage = `HTTP ${response.status} ${response.statusText}`;
  try {
    const errorBody = await response.json();
    // OData error shape: { error: { code: string, message: string } }
    if (errorBody?.error?.message) {
      errorMessage = `${errorMessage} — ${errorBody.error.message}`;
    }
  } catch {
    // Body was not JSON — keep the HTTP status message
  }

  throw new Error(errorMessage);
}

// ---------------------------------------------------------------------------
// Public API
// ---------------------------------------------------------------------------

/**
 * Retrieve a list of records from an entity set.
 *
 * @param entitySet  Plural entity set name, e.g. "contacts"
 * @param options    Optional OData query parameters
 */
export async function getRecords<T>(
  entitySet: string,
  options: ODataQueryOptions = {}
): Promise<T[]> {
  const url = `${API_BASE}/${entitySet}${buildQueryString(options)}`;

  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
    },
  });

  const data = await handleResponse<ODataListResponse<T>>(response);
  return data.value;
}

/**
 * Retrieve a single record by its GUID.
 *
 * @param entitySet  Plural entity set name, e.g. "contacts"
 * @param id         Record GUID
 * @param options    Optional OData query parameters ($select, $expand)
 */
export async function getRecord<T>(
  entitySet: string,
  id: string,
  options: ODataQueryOptions = {}
): Promise<T> {
  const url = `${API_BASE}/${entitySet}(${id})${buildQueryString(options)}`;

  const response = await fetch(url, {
    method: 'GET',
    headers: {
      Accept: 'application/json',
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
    },
  });

  return handleResponse<T>(response);
}

/**
 * Create a new record.
 * Automatically attaches the anti-forgery token required by Power Pages.
 *
 * @param entitySet  Plural entity set name, e.g. "contacts"
 * @param data       Plain object matching the entity schema
 * @returns          The created record (server echoes it back)
 */
export async function createRecord<T>(
  entitySet: string,
  data: Record<string, unknown>
): Promise<T> {
  const url = `${API_BASE}/${entitySet}`;

  const response = await fetch(url, {
    method: 'POST',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
      '__RequestVerificationToken': getAntiForgeryToken(),
    },
    body: JSON.stringify(data),
  });

  return handleResponse<T>(response);
}

/**
 * Update an existing record (partial update via PATCH).
 * Automatically attaches the anti-forgery token required by Power Pages.
 *
 * @param entitySet  Plural entity set name, e.g. "contacts"
 * @param id         Record GUID
 * @param data       Partial object with only the fields to update
 */
export async function updateRecord(
  entitySet: string,
  id: string,
  data: Record<string, unknown>
): Promise<void> {
  const url = `${API_BASE}/${entitySet}(${id})`;

  const response = await fetch(url, {
    method: 'PATCH',
    headers: {
      Accept: 'application/json',
      'Content-Type': 'application/json',
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
      '__RequestVerificationToken': getAntiForgeryToken(),
    },
    body: JSON.stringify(data),
  });

  await handleResponse<void>(response);
}

/**
 * Delete a record by its GUID.
 * Automatically attaches the anti-forgery token required by Power Pages.
 *
 * @param entitySet  Plural entity set name, e.g. "contacts"
 * @param id         Record GUID
 */
export async function deleteRecord(
  entitySet: string,
  id: string
): Promise<void> {
  const url = `${API_BASE}/${entitySet}(${id})`;

  const response = await fetch(url, {
    method: 'DELETE',
    headers: {
      'OData-MaxVersion': '4.0',
      'OData-Version': '4.0',
      '__RequestVerificationToken': getAntiForgeryToken(),
    },
  });

  await handleResponse<void>(response);
}
