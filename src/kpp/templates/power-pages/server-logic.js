// server-logic.js — Power Pages Server-Side JavaScript Skeleton
//
// No browser APIs, no npm, ECMAScript 2023 only.
// Runs inside the Power Pages Liquid / server-side JS sandbox.
// Replace {{ENTITY_SET_NAME}} with the plural entity set name, e.g. "contacts".
//
// Reference:
//   https://learn.microsoft.com/en-us/power-pages/configure/server-side-js

// ---------------------------------------------------------------------------
// GET — Retrieve one or more records
// ---------------------------------------------------------------------------
async function get(context) {
  try {
    const entitySetName = '{{ENTITY_SET_NAME}}';
    const id = context.params?.id;

    let result;
    if (id) {
      result = await context.webApi.retrieveRecord(entitySetName, id);
    } else {
      const options = context.params?.filter
        ? `?$filter=${encodeURIComponent(context.params.filter)}`
        : '';
      result = await context.webApi.retrieveMultipleRecords(
        entitySetName,
        options
      );
    }

    context.response.status = 200;
    context.response.body = result;
  } catch (err) {
    Server.Logger.logError(`[server-logic][GET] ${err.message ?? err}`);
    context.response.status = 500;
    context.response.body = { error: err.message ?? 'Internal server error' };
  }
}

// ---------------------------------------------------------------------------
// POST — Create a new record (validate-then-write pattern)
// ---------------------------------------------------------------------------
async function post(context) {
  try {
    const entitySetName = '{{ENTITY_SET_NAME}}';
    const payload = context.request.body;

    // --- Validation ---
    if (!payload) {
      context.response.status = 400;
      context.response.body = { error: 'Request body is required.' };
      return;
    }

    const requiredFields = ['{{REQUIRED_FIELD_1}}', '{{REQUIRED_FIELD_2}}'];
    const missing = requiredFields.filter((f) => !payload[f]);
    if (missing.length > 0) {
      context.response.status = 400;
      context.response.body = {
        error: `Missing required fields: ${missing.join(', ')}`,
      };
      return;
    }

    // --- Write ---
    const created = await context.webApi.createRecord(entitySetName, payload);

    Server.Logger.logInfo(
      `[server-logic][POST] Created ${entitySetName} record: ${created.id}`
    );

    context.response.status = 201;
    context.response.body = created;
  } catch (err) {
    Server.Logger.logError(`[server-logic][POST] ${err.message ?? err}`);
    context.response.status = 500;
    context.response.body = { error: err.message ?? 'Internal server error' };
  }
}

// ---------------------------------------------------------------------------
// PUT — Full replacement update of an existing record
// ---------------------------------------------------------------------------
async function put(context) {
  try {
    const entitySetName = '{{ENTITY_SET_NAME}}';
    const id = context.params?.id;

    if (!id) {
      context.response.status = 400;
      context.response.body = { error: 'Record id is required in params.' };
      return;
    }

    const payload = context.request.body;
    await context.webApi.updateRecord(entitySetName, id, payload);

    Server.Logger.logInfo(
      `[server-logic][PUT] Updated ${entitySetName} record: ${id}`
    );

    context.response.status = 200;
    context.response.body = { id };
  } catch (err) {
    Server.Logger.logError(`[server-logic][PUT] ${err.message ?? err}`);
    context.response.status = 500;
    context.response.body = { error: err.message ?? 'Internal server error' };
  }
}

// ---------------------------------------------------------------------------
// PATCH — Partial update of an existing record
// ---------------------------------------------------------------------------
async function patch(context) {
  try {
    const entitySetName = '{{ENTITY_SET_NAME}}';
    const id = context.params?.id;

    if (!id) {
      context.response.status = 400;
      context.response.body = { error: 'Record id is required in params.' };
      return;
    }

    const payload = context.request.body;
    await context.webApi.updateRecord(entitySetName, id, payload);

    Server.Logger.logInfo(
      `[server-logic][PATCH] Patched ${entitySetName} record: ${id}`
    );

    context.response.status = 200;
    context.response.body = { id };
  } catch (err) {
    Server.Logger.logError(`[server-logic][PATCH] ${err.message ?? err}`);
    context.response.status = 500;
    context.response.body = { error: err.message ?? 'Internal server error' };
  }
}

// ---------------------------------------------------------------------------
// DEL — Delete a record
// ---------------------------------------------------------------------------
async function del(context) {
  try {
    const entitySetName = '{{ENTITY_SET_NAME}}';
    const id = context.params?.id;

    if (!id) {
      context.response.status = 400;
      context.response.body = { error: 'Record id is required in params.' };
      return;
    }

    await context.webApi.deleteRecord(entitySetName, id);

    Server.Logger.logInfo(
      `[server-logic][DEL] Deleted ${entitySetName} record: ${id}`
    );

    context.response.status = 204;
    context.response.body = null;
  } catch (err) {
    Server.Logger.logError(`[server-logic][DEL] ${err.message ?? err}`);
    context.response.status = 500;
    context.response.body = { error: err.message ?? 'Internal server error' };
  }
}
