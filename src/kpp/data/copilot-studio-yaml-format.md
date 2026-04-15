# Copilot Studio YAML Authoring Reference

## Cloned Agent Directory Structure

When you clone or export a Copilot Studio agent via the PAC CLI (`pac copilot clone`), the resulting directory follows this layout:

```
my-agent/
├── agent.mcs.yaml                  # Root agent manifest
├── topics/                         # Conversation topics
│   ├── greeting.topic.mcs.yaml
│   ├── escalate.topic.mcs.yaml
│   └── unknown-intent.topic.mcs.yaml
├── actions/                        # Action definitions (connector-based)
│   └── get-customer-record.action.mcs.yaml
├── workflows/                      # Power Automate flows invoked by the agent
│   └── send-confirmation/
│       └── workflow.json           # Flow definition (exported)
├── trigger/                        # Trigger configuration (if applicable)
│   └── trigger.mcs.yaml
├── knowledge/
│   └── files/                      # Uploaded knowledge documents
│       └── product-faq.pdf
├── settings.mcs.yml                # Agent-level settings
├── connectionreferences.mcs.yml    # Connection reference declarations
└── icon.png                        # Agent icon (512×512 recommended)
```

### Key File Roles

| File | Purpose |
|------|---------|
| `agent.mcs.yaml` | Agent name, description, instructions, schema version |
| `*.topic.mcs.yaml` | Individual conversation dialogs |
| `*.action.mcs.yaml` | Connector-based action definitions |
| `workflow.json` | Power Automate flow (full definition JSON) |
| `settings.mcs.yml` | Orchestration mode, auth, welcome message |
| `connectionreferences.mcs.yml` | Logical name → connector bindings |

---

## File Naming Conventions

| Artifact | Convention | Example |
|----------|------------|---------|
| Topics | `{slug}.topic.mcs.yaml` | `check-order-status.topic.mcs.yaml` |
| Actions | `{slug}.action.mcs.yaml` | `create-support-ticket.action.mcs.yaml` |
| Trigger | `trigger.mcs.yaml` | (fixed name) |
| Settings | `settings.mcs.yml` | (fixed name) |
| Connection refs | `connectionreferences.mcs.yml` | (fixed name) |
| Root manifest | `agent.mcs.yaml` | (fixed name) |

**Rules:**
- Always use **kebab-case** for slug portions (lowercase, hyphens, no underscores)
- The `.mcs.yaml` extension identifies Copilot Studio authoring files
- Type suffixes (`.topic.`, `.action.`) are required — do not omit them
- Workflow subdirectories use the workflow slug as the folder name

---

## Topic YAML Structure

Every topic file uses `kind: AdaptiveDialog` as its root kind. The dialog is defined under `beginDialog`.

### Minimal Topic

```yaml
kind: AdaptiveDialog
modelDescription: null
beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent:
    displayName: Check Order Status
    triggerQueries:
      - What is my order status?
      - Where is my order?
      - Track my package
  actions:
    - kind: SendActivity
      id: sendGreeting
      activity:
        text:
          - Hi! Let me look up your order.
```

### Complete Topic Example — Order Status

```yaml
kind: AdaptiveDialog
modelDescription: Handles customer order status inquiries with order number collection and status display.
beginDialog:
  kind: OnRecognizedIntent
  id: main
  intent:
    displayName: Order Status
    triggerQueries:
      - Check order status
      - Where is my order
      - Track my shipment
      - Order tracking
  actions:
    - kind: SendActivity
      id: sendIntro
      activity:
        text:
          - I can help you check your order status.

    - kind: Question
      id: askOrderNumber
      alwaysPrompt: false
      variable: Topic.OrderNumber
      prompt:
        text:
          - Please enter your order number (e.g. ORD-12345):
      entity:
        kind: EmbeddedEntity
        definition:
          kind: ClosedListEntity
          smartMatchingEnabled: true
          items: []
      interruptionPolicy:
        allowInterruption: true

    - kind: SetVariable
      id: setSearchVar
      variable: Topic.SearchQuery
      value: =Topic.OrderNumber

    - kind: InvokeFlowAction
      id: lookupOrder
      input:
        binding:
          OrderNumber: =Topic.OrderNumber
      output:
        binding:
          OrderStatus: Topic.Status
          EstimatedDelivery: Topic.DeliveryDate
      flowId: /providers/Microsoft.Flow/flows/send-confirmation

    - kind: ConditionGroup
      id: checkStatus
      conditions:
        - id: conditionShipped
          condition: =Topic.Status = "Shipped"
          actions:
            - kind: SendActivity
              id: sendShipped
              activity:
                text:
                  - "Your order {Topic.OrderNumber} has shipped! Estimated delivery: {Topic.DeliveryDate}"

        - id: conditionProcessing
          condition: =Topic.Status = "Processing"
          actions:
            - kind: SendActivity
              id: sendProcessing
              activity:
                text:
                  - "Your order {Topic.OrderNumber} is still being processed. We'll notify you when it ships."

      elseActions:
        - kind: SendActivity
          id: sendUnknown
          activity:
            text:
              - "I couldn't find a status for order {Topic.OrderNumber}. Please contact support."

    - kind: EndDialog
      id: endMain
```

---

## Kind Types Reference

| Kind | Category | Description |
|------|----------|-------------|
| `AdaptiveDialog` | Root | Top-level container for a topic |
| `OnRecognizedIntent` | Trigger | Fires when NLU matches this topic's intent |
| `OnConversationStart` | Trigger | Fires when a new conversation begins (greeting topic) |
| `OnUnknownIntent` | Trigger | Fires when no intent is matched (fallback topic) |
| `SendActivity` | Action | Sends a text, card, or media message to the user |
| `Question` | Action | Asks the user for input and stores the response in a variable |
| `ConditionGroup` | Action | Branches execution based on Power Fx conditions |
| `SearchAndSummarizeContent` | Action | Generative AI knowledge search and summarization |
| `EndDialog` | Action | Terminates the current dialog |
| `InvokeFlowAction` | Action | Calls a Power Automate flow and captures outputs |
| `SetVariable` | Action | Assigns a value (literal or Power Fx expression) to a variable |
| `ParseValue` | Action | Deserializes JSON into a typed variable |
| `HttpRequest` | Action | Makes a direct HTTP call (connector not required) |
| `AdaptiveCardTemplate` | Activity | Embeds an Adaptive Card JSON definition inline |

---

## Variable Scoping

| Prefix | Scope | Lifetime | Access |
|--------|-------|----------|--------|
| `Topic.` | Current topic only | Duration of topic dialog | Read/Write within topic |
| `Global.` | All topics and actions | Entire conversation session | Read/Write anywhere |
| `System.` | Read-only system values | Entire conversation session | Read-only |

### Common System Variables

| Variable | Type | Value |
|----------|------|-------|
| `System.User.DisplayName` | String | Authenticated user's display name |
| `System.User.Email` | String | Authenticated user's email |
| `System.Conversation.Id` | String | Unique conversation identifier |
| `System.Channel` | String | Channel name (e.g. "msteams", "webchat") |
| `System.Activity.Text` | String | Raw user utterance text |

---

## Power Fx Expressions

All expressions must be prefixed with `=` when used as values in YAML:

```yaml
# String concatenation
value: ="Hello, " & Topic.UserName & "!"

# Conditional expression
value: =If(Topic.Score > 90, "Excellent", "Good")

# Date formatting
value: =Text(Now(), "mmm d, yyyy")

# JSON property access (after ParseValue)
value: =Topic.ResponseObj.items[0].name

# Blank check
condition: =IsBlank(Topic.OrderNumber)

# Type coercion
value: =Text(Topic.Count)
```

**Rules:**
- Expressions referencing variables must use the `=` prefix
- Literal string values do NOT use the `=` prefix
- Power Fx functions are case-insensitive but PascalCase is conventional
- Use `&` for string concatenation (not `+`)

---

## Adaptive Card Embedding

Embed Adaptive Cards inline using `AdaptiveCardTemplate` as the activity kind:

```yaml
- kind: SendActivity
  id: sendStatusCard
  activity:
    kind: AdaptiveCardTemplate
    cardTemplate:
      type: AdaptiveCard
      version: "1.5"
      body:
        - type: TextBlock
          text: "Order Status: ${status}"
          weight: Bolder
          size: Medium
        - type: TextBlock
          text: "Estimated Delivery: ${deliveryDate}"
          isSubtle: true
      actions:
        - type: Action.OpenUrl
          title: Track Package
          url: "${trackingUrl}"
    cardData:
      status: =Topic.Status
      deliveryDate: =Topic.DeliveryDate
      trackingUrl: =Topic.TrackingUrl
```

**Notes:**
- `cardTemplate` uses Adaptive Card schema syntax with `${}` template bindings
- `cardData` maps template variables to Power Fx expressions
- Supported up to Adaptive Card schema version 1.5

---

## Connection References YAML

```yaml
# connectionreferences.mcs.yml
connectionReferences:
  - logicalName: shared_commondataservice
    connectionId: /providers/Microsoft.PowerApps/apis/shared_commondataservice/connections/abc123
    connectorId: /providers/Microsoft.PowerApps/apis/shared_commondataservice

  - logicalName: shared_office365
    connectionId: /providers/Microsoft.PowerApps/apis/shared_office365/connections/def456
    connectorId: /providers/Microsoft.PowerApps/apis/shared_office365

  - logicalName: shared_sharepointonline
    connectionId: /providers/Microsoft.PowerApps/apis/shared_sharepointonline/connections/ghi789
    connectorId: /providers/Microsoft.PowerApps/apis/shared_sharepointonline
```

**Notes:**
- `logicalName` must match the reference name used in action definitions
- `connectionId` is environment-specific — use solution connection references for ALM
- Always use solution-aware connection references (not hard-coded IDs) in managed solutions

---

## Settings YAML

```yaml
# settings.mcs.yml
schemaVersion: "1.0"

generativeOrchestration:
  enabled: true                    # false = classic topic-based routing

authentication:
  type: IntegratedAuthMicrosoftEntra  # Options: None, IntegratedAuthMicrosoftEntra, Manual

welcomeMessage:
  enabled: true
  message: "Hello! I'm here to help. What can I assist you with today?"

endConversationMessage:
  enabled: true
  message: "Thank you for chatting with me. Have a great day!"

language:
  default: en-US

knowledgeSearchSettings:
  maxResults: 5
  contentSources:
    - SharePoint
    - UploadedFiles

channelSettings:
  msTeams:
    enabled: true
    welcomeMessageEnabled: false   # Teams handles its own welcome
  webChat:
    enabled: true
  directLine:
    enabled: true
```

**Key Settings:**

| Setting | Values | Notes |
|---------|--------|-------|
| `generativeOrchestration.enabled` | `true` / `false` | `true` enables AI-powered topic routing |
| `authentication.type` | `None`, `IntegratedAuthMicrosoftEntra`, `Manual` | Entra = SSO via Teams/SharePoint |
| `language.default` | BCP-47 code (e.g. `en-US`) | Primary language for NLU model |

---

## PAC CLI Agent Operations

```bash
# Clone agent to local directory
pac copilot agent clone --environment-id <env-id> --agent-id <agent-id> --output-directory ./my-agent

# Push local changes back to environment
pac copilot agent push --environment-id <env-id> --source-directory ./my-agent

# List agents in environment
pac copilot agent list --environment-id <env-id>

# Package agent into solution
pac solution pack --zipfile ./agent-solution.zip --folder ./solution-src

# Validate YAML before push
pac copilot agent validate --source-directory ./my-agent
```
