# Agent Flow Patterns Reference

## Flow Types Decision Matrix

| Criterion | Agent Flow | Cloud Flow | Connector Action |
|-----------|-----------|------------|-----------------|
| **Trigger** | "When an agent calls the flow" | Schedule, Event, HTTP, etc. | Inline in agent action |
| **Invocation** | Called by Copilot Studio agent | Called by any trigger | Called by agent action step |
| **Multi-step logic** | Yes — full flow canvas | Yes — full flow canvas | No — single API call only |
| **Return values to agent** | Yes — via "Respond to the agent" | Not natively | Yes — via connector response |
| **Requires Power Automate** | Yes | Yes | No (connector built-in) |
| **Authentication** | User or maker auth | Maker auth (typically) | Delegated connection |
| **Best for** | Complex multi-step agent tasks | Background automation | Simple single-operation tasks |
| **Input/output types** | String, Number, Boolean only | Any | Any connector schema |
| **Max execution time** | 100 seconds (sync) / unlimited (async after Respond) | 30 days | Per connector limits |
| **Cost** | Power Automate run charges | Power Automate run charges | Included in agent licensing |

---

## Decision Guide

Use this flowchart to choose the right integration type:

```
Does the agent need to call an external service?
│
├─ No → Use topic logic alone (Power Fx, variables, conditions)
│
└─ Yes
   │
   ├─ Is it a single API call with a supported connector?
   │   └─ Yes → Use Connector Action (simplest, no flow needed)
   │
   └─ No — need multiple steps, conditional logic, or data transformation?
       │
       ├─ Yes, and it must return results to the agent conversation?
       │   └─ Yes → Use Agent Flow (required for agent-facing sync results)
       │
       └─ Yes, but it runs in the background (fire-and-forget)?
           ├─ Still use Agent Flow — respond immediately, then continue async
           └─ Or trigger a separate Cloud Flow via HTTP connector
```

### Quick Cheat Sheet

- **Single lookup** (get customer, check status) → Connector Action
- **Multi-step with agent response** (create ticket → notify → return ID) → Agent Flow
- **Background job** (send email, update record, no return needed) → Agent Flow (respond empty, continue) or Cloud Flow triggered by HTTP
- **Scheduled automation** (nightly sync, report generation) → Cloud Flow (no agent involvement)

---

## Generative vs Classic Orchestration Comparison

| Capability | Generative Orchestration | Classic Orchestration |
|-----------|------------------------|----------------------|
| **Topic selection** | AI matches user intent to topics automatically | Triggers required; exact phrase or entity match |
| **Tool/action invocation** | AI decides which actions to invoke based on description | Explicitly called in topic actions |
| **Knowledge search** | Integrated into conversation flow automatically | Must add SearchAndSummarizeContent action manually |
| **Multi-intent handling** | Handles multiple intents in single utterance | One topic per utterance |
| **Input collection** | AI infers from context; asks only for what's needed | Question nodes in fixed sequence |
| **Response generation** | Generative — synthesizes from knowledge + actions | Static message templates |
| **Predictability** | Lower — AI-driven | Higher — deterministic |
| **Customization** | Via instructions and topic descriptions | Via explicit topic authoring |
| **Recommended for** | General-purpose assistants, broad knowledge tasks | Compliance-sensitive, scripted workflows |
| **Setting** | `generativeOrchestration.enabled: true` | `generativeOrchestration.enabled: false` |

---

## Required Agent Flow Pattern

Every flow intended to be called by an agent **must** follow this pattern:

### Trigger: "When an agent calls the flow"

```
[Trigger: When an agent calls the flow]
  │
  ├─ Input Parameters (defined in trigger):
  │   ├─ OrderNumber (Text)
  │   └─ CustomerEmail (Text)
  │
  ├─ [Action 1: Get item from SharePoint]
  │
  ├─ [Action 2: Condition — if item found]
  │   ├─ Yes: [Action 3a: Update item]
  │   └─ No:  [Action 3b: Create item]
  │
  └─ [Respond to the agent]
      └─ Output Parameters:
          ├─ TicketId (Text): result of action
          └─ Status (Text): "Created" or "Updated"
```

### YAML Representation (topic invoking the flow)

```yaml
- kind: InvokeFlowAction
  id: createTicket
  flowId: /providers/Microsoft.Flow/flows/{flow-guid}
  input:
    binding:
      OrderNumber: =Topic.OrderNumber
      CustomerEmail: =System.User.Email
  output:
    binding:
      TicketId: Topic.CreatedTicketId
      Status: Topic.TicketStatus
```

### Rules

1. The trigger **must** be "When an agent calls the flow" — no other trigger works
2. The flow **must** end with "Respond to the agent" to return values
3. All input/output must use allowed types (see I/O Constraints below)
4. The flow must be saved and published before the agent can call it
5. The flow must be in the same environment as the agent

---

## I/O Constraints

| Constraint | Limit | Notes |
|------------|-------|-------|
| **Allowed input types** | String, Number, Boolean | No arrays, objects, or complex types |
| **Allowed output types** | String, Number, Boolean | Parse JSON strings with ParseValue in topic |
| **Payload size** | 1 MB per parameter | Applies to both inputs and outputs |
| **Synchronous timeout** | 100 seconds | Flow must complete and respond within 100s |
| **Long-running pattern** | Use "Respond to the agent" early, then continue | Agent gets response; flow continues asynchronously |
| **Max parameters** | No hard limit (practical: keep under 20) | More parameters = more cognitive overhead |
| **Null handling** | Empty string for optional String params | No null type; use empty string or 0 |

### Passing Complex Data

When you need to pass objects or arrays:

**Input (agent → flow):** Serialize to JSON string in topic, pass as String parameter, parse in flow with Parse JSON action.

**Output (flow → agent):** Serialize to JSON string in flow, pass as String output, use `ParseValue` in topic:

```yaml
- kind: ParseValue
  id: parseResponse
  variable: Topic.ResponseObj
  valueType:
    kind: Table
    properties:
      - id: itemName
        displayName: Item Name
        type:
          kind: String
      - id: quantity
        displayName: Quantity
        type:
          kind: Number
  value: =Topic.RawJsonString
```

---

## Authentication Modes

| Mode | Description | When to Use |
|------|-------------|-------------|
| **User authentication (delegated)** | Flow runs as the signed-in user | Actions that must respect user permissions (SharePoint, Outlook) |
| **Maker authentication** | Flow runs as the flow owner/maker | Background tasks, admin operations, service accounts |
| **Specific connections** | Flow uses explicitly selected connections | Shared service accounts, dedicated integration users |

### Configuring User Authentication in Agent

In `settings.mcs.yml`:

```yaml
authentication:
  type: IntegratedAuthMicrosoftEntra
```

Then in the flow, connections using "Signed-in user" will receive the agent user's token.

**Warning:** User auth requires the user to grant consent on first use. Ensure consent prompts are handled gracefully in the conversation.

---

## Channel Support Matrix — User Authentication

| Channel | User Auth Supported | Notes |
|---------|-------------------|-------|
| Custom Website (Direct Line) | Yes | Requires token endpoint setup |
| Microsoft Teams | Yes | Native SSO — no user prompt needed |
| SharePoint | Yes | Native SSO via SharePoint page |
| Demo Website | No | Unauthenticated channel |
| Facebook | No | External channel — no Entra ID |
| Mobile App (Direct Line) | No | Requires custom auth implementation |
| Email | No | Asynchronous — no auth flow |
| Telephony | No | Voice channel — no auth support |

---

## Description Quality for Generative Orchestration

When generative orchestration is enabled, the **agent description**, **topic descriptions**, and **action descriptions** are used by the AI to decide routing and invocation. Description quality directly impacts accuracy.

### Rules

1. Describe **what the action does**, not what it is
2. Include **when to use it** (trigger conditions)
3. Specify **key inputs and outputs** in plain language
4. Use **business domain terminology** users would say
5. Keep descriptions under 200 characters for actions, under 1000 for topics

### Good vs Bad Examples

| Type | Bad Description | Good Description |
|------|----------------|-----------------|
| Action | `GetOrder` | `Retrieves order details including status, shipping date, and items by order number. Use when customer asks about a specific order.` |
| Topic | `Order Topic` | `Handles all order-related inquiries: status checks, cancellations, returns, and delivery estimates.` |
| Agent | `HR Assistant` | `Assists employees with HR questions: leave balances, policy lookups, onboarding tasks, and benefits enrollment. Does not handle payroll.` |

### Action Description Template

```
[Verb] [what it does] including [key data returned/affected].
Use when [trigger scenario].
Requires: [key inputs].
Returns: [key outputs].
```

Example:
```
Searches the customer database for account records matching email or phone number.
Use when a customer asks to look up their account or verify their information.
Requires: email address or phone number.
Returns: customer ID, name, account status, and last order date.
```

---

## Converting Cloud Flows to Agent Flows

**Important:** Conversion is one-way. You cannot convert an agent flow back to a cloud flow.

### Requirements for Conversion

- Flow must currently use "Manually trigger a flow" trigger
- All inputs must be compatible types (String, Number, Boolean)
- Flow must be owned by a user with both Power Automate and Copilot Studio licenses

### Conversion Steps

1. Open the flow in Power Automate
2. Select **Edit** → **Settings** → **Convert to agent flow**
3. Review and confirm input parameter mapping
4. Power Automate replaces the manual trigger with "When an agent calls the flow"
5. Add "Respond to the agent" at the end if not present
6. Save and publish the flow
7. In Copilot Studio, add the flow as an action: **Actions** → **Add an action** → **Use a flow**

### What Changes After Conversion

| Before (Cloud Flow) | After (Agent Flow) |
|--------------------|-------------------|
| "Manually trigger a flow" trigger | "When an agent calls the flow" trigger |
| Accessible from Power Apps button | Accessible from Copilot Studio agent |
| Can be scheduled via recurrence | Cannot be scheduled |
| No built-in "respond to caller" | "Respond to the agent" terminal action |

---

## Flow Best Practices for Agent Development

```yaml
# Naming convention for agent-facing flows
# Pattern: [Agent Name] - [Action Description]
# Examples:
#   "HR Bot - Get Leave Balance"
#   "Order Agent - Create Support Ticket"
#   "IT Helpdesk - Reset User Password"

# Always add a description to the trigger:
# "Called by the [Agent Name] agent when [trigger scenario]."
```

- Keep flows **focused** — one logical operation per flow
- Always handle **error paths** and return a status/error message string
- Use **environment variables** for URLs, IDs, and configuration — not hardcoded values
- **Test flows independently** in Power Automate before connecting to the agent
- Set `Respond to the agent` **as early as possible** to avoid timeout; continue async work after
- Use **solution-aware flows** (not personal flows) for ALM and environment promotion
