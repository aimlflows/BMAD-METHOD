# Custom Engine Agent Patterns — Teams SDK v2

## NPM Packages

| Package | Purpose |
|---------|---------|
| `@microsoft/teams.apps` | Core Teams app framework — activity handler, middleware, routing |
| `@microsoft/teams.ai` | AI capabilities — ChatPrompt, function calling, tool definitions |
| `@microsoft/teams.openai` | Azure OpenAI and OpenAI direct model provider |
| `@microsoft/teams.mcpclient` | MCP client plugin — connect to MCP servers as tool providers |
| `@microsoft/teams.a2a` | Agent-to-Agent (A2A) plugin — orchestrate multiple agents |
| `@microsoft/teams.dev` | Dev utilities — local testing, activity simulation, DevTools |

### Installation

```bash
npm install @microsoft/teams.apps @microsoft/teams.ai @microsoft/teams.openai
# Optional:
npm install @microsoft/teams.mcpclient @microsoft/teams.a2a
npm install --save-dev @microsoft/teams.dev
```

---

## Project Structure

```
my-agent/
├── appPackage/
│   ├── manifest.json               # Teams app manifest (v1.21+)
│   ├── color.png                   # 192×192 color icon
│   └── outline.png                 # 32×32 outline icon
├── src/
│   ├── index.ts                    # App entry point
│   ├── app.ts                      # App + plugin configuration
│   ├── handlers/
│   │   ├── messageHandler.ts       # onActivity handlers
│   │   └── actionHandlers.ts       # Adaptive card action handlers
│   ├── tools/
│   │   └── index.ts                # Tool/function definitions
│   └── prompts/
│       └── system.txt              # System prompt (or inline)
├── env/
│   ├── .env.local                  # Local dev environment
│   ├── .env.dev                    # Dev environment
│   └── .env.prod                   # Production environment
├── infra/
│   ├── azure.bicep                 # Azure infrastructure (Bicep)
│   └── azure.parameters.json       # Bicep parameters
├── m365agents.yml                  # Teams Toolkit project config
├── package.json
└── tsconfig.json
```

---

## Core Pattern: App + ChatPrompt

Complete example of a Teams bot using ChatPrompt for conversational AI:

```typescript
// src/app.ts
import { App } from "@microsoft/teams.apps";
import { ChatPrompt } from "@microsoft/teams.ai";
import { OpenAIModel } from "@microsoft/teams.openai";
import { getTurnState, TurnState } from "./state";
import { tools, toolHandlers } from "./tools";

// LLM model configuration (see LLM Configuration Options below)
const model = new OpenAIModel({
  azureEndpoint: process.env.AZURE_OPENAI_ENDPOINT!,
  azureDeployment: process.env.AZURE_OPENAI_DEPLOYMENT!,
  azureApiKey: process.env.AZURE_OPENAI_API_KEY!,
});

// Create the Teams app
export const app = new App({
  // Bot Framework adapter config (credentials injected by Teams Toolkit)
  adapter: {
    appId: process.env.BOT_ID!,
    appPassword: process.env.BOT_PASSWORD!,
  },
});

// Handle incoming messages
app.on("message", async (ctx, next) => {
  const state = await getTurnState(ctx);

  // Build the prompt with conversation history
  const prompt = new ChatPrompt({
    instructions: `You are a helpful assistant for Contoso employees.
You have access to HR and project management tools.
Always be concise and professional.
Today's date is ${new Date().toLocaleDateString("en-US")}.`,
    model,
    tools,
    history: {
      messages: state.conversation.history,
      maxTokens: 4000,
    },
  });

  // Stream the response
  await ctx.streamingResponse(async (stream) => {
    const response = await prompt.send(ctx.activity.text, {
      onChunk: (chunk) => stream.emit(chunk),
      onToolCall: async (toolCall) => {
        const handler = toolHandlers[toolCall.function.name];
        if (!handler) throw new Error(`Unknown tool: ${toolCall.function.name}`);
        return handler(JSON.parse(toolCall.function.arguments), ctx);
      },
    });

    // Persist conversation history
    state.conversation.history.push(
      { role: "user", content: ctx.activity.text },
      { role: "assistant", content: response.content }
    );
    await state.save(ctx);

    return response.content;
  });

  await next();
});

// src/index.ts
import { app } from "./app";

app.start().then(() => {
  console.log(`Bot running on port ${process.env.PORT ?? 3978}`);
});
```

### State Management

```typescript
// src/state.ts
import { TurnContext } from "botbuilder";
import { MemoryStorage, ConversationState } from "botbuilder";

export interface ConversationData {
  history: { role: string; content: string }[];
  userData: Record<string, unknown>;
}

export interface TurnState {
  conversation: ConversationData;
  save: (ctx: TurnContext) => Promise<void>;
}

const storage = new MemoryStorage(); // Use Azure Cosmos DB or Table Storage in prod
const conversationState = new ConversationState(storage);

export async function getTurnState(ctx: TurnContext): Promise<TurnState> {
  const conversationData = conversationState.createProperty<ConversationData>("data");
  const data = await conversationData.get(ctx, {
    history: [],
    userData: {},
  });

  return {
    conversation: data,
    save: async (turnCtx) => {
      await conversationState.saveChanges(turnCtx);
    },
  };
}
```

---

## LLM Configuration Options

### Azure OpenAI

```typescript
import { OpenAIModel } from "@microsoft/teams.openai";

const model = new OpenAIModel({
  azureEndpoint: process.env.AZURE_OPENAI_ENDPOINT!,      // https://contoso.openai.azure.com/
  azureDeployment: process.env.AZURE_OPENAI_DEPLOYMENT!,  // gpt-4o
  azureApiKey: process.env.AZURE_OPENAI_API_KEY!,
  // Optional:
  azureApiVersion: "2024-10-21",
  maxRetries: 3,
  timeout: 60000,
});
```

### OpenAI Direct

```typescript
const model = new OpenAIModel({
  apiKey: process.env.OPENAI_API_KEY!,
  model: "gpt-4o",
  organization: process.env.OPENAI_ORG_ID,  // optional
});
```

### Custom Endpoint (Ollama / vLLM / Compatible)

```typescript
const model = new OpenAIModel({
  apiKey: "ollama",                                    // Required but unused by Ollama
  model: "llama3.2",
  baseURL: process.env.OLLAMA_BASE_URL ?? "http://localhost:11434/v1",
  // For vLLM:
  // baseURL: "http://localhost:8000/v1",
  // apiKey: process.env.VLLM_API_KEY,
});
```

---

## Function / Tool Calling

### Tool Definition

```typescript
// src/tools/index.ts
import { Tool } from "@microsoft/teams.ai";
import { TurnContext } from "botbuilder";

export const tools: Tool[] = [
  {
    type: "function",
    function: {
      name: "get_leave_balance",
      description:
        "Retrieves the current leave balance for the signed-in employee. " +
        "Returns vacation, sick, and personal days remaining. " +
        "Call this when the user asks about their remaining leave or vacation days.",
      parameters: {
        type: "object",
        properties: {
          leave_type: {
            type: "string",
            enum: ["vacation", "sick", "personal", "all"],
            description: "Type of leave to query. Use 'all' if not specified.",
          },
        },
        required: [],
      },
    },
  },
  {
    type: "function",
    function: {
      name: "submit_leave_request",
      description:
        "Submits a leave request for the signed-in employee. " +
        "IMPORTANT: Always confirm the dates and leave type with the user before calling this function.",
      parameters: {
        type: "object",
        properties: {
          start_date: {
            type: "string",
            description: "Start date in YYYY-MM-DD format",
          },
          end_date: {
            type: "string",
            description: "End date in YYYY-MM-DD format",
          },
          leave_type: {
            type: "string",
            enum: ["vacation", "sick", "personal"],
          },
          reason: {
            type: "string",
            description: "Optional reason for the leave request",
          },
        },
        required: ["start_date", "end_date", "leave_type"],
      },
    },
  },
];
```

### Tool Handlers

```typescript
// src/tools/handlers.ts
import { TurnContext } from "botbuilder";

type ToolHandler = (args: Record<string, unknown>, ctx: TurnContext) => Promise<string>;

export const toolHandlers: Record<string, ToolHandler> = {
  get_leave_balance: async (args, ctx) => {
    const leaveType = (args.leave_type as string) ?? "all";
    // Call your API
    const response = await fetch(`${process.env.HR_API_URL}/leave/balance?type=${leaveType}`, {
      headers: {
        Authorization: `Bearer ${await getUserToken(ctx)}`,
      },
    });
    if (!response.ok) {
      return JSON.stringify({ error: "Failed to retrieve leave balance" });
    }
    const data = await response.json();
    return JSON.stringify(data);
  },

  submit_leave_request: async (args, ctx) => {
    const response = await fetch(`${process.env.HR_API_URL}/leave/request`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${await getUserToken(ctx)}`,
      },
      body: JSON.stringify(args),
    });
    if (!response.ok) {
      return JSON.stringify({ error: "Failed to submit leave request", status: response.status });
    }
    const data = await response.json();
    return JSON.stringify({ success: true, requestId: data.id, status: data.status });
  },
};

async function getUserToken(ctx: TurnContext): Promise<string> {
  // Implement SSO token exchange using Bot SSO flow
  // See Teams SSO documentation for implementation
  return process.env.DEV_USER_TOKEN ?? "";
}
```

---

## Streaming Responses

```typescript
app.on("message", async (ctx, next) => {
  await ctx.streamingResponse(async (stream) => {
    const prompt = new ChatPrompt({ instructions: "...", model, tools });

    const response = await prompt.send(ctx.activity.text, {
      onChunk: (chunk) => {
        // Each chunk is a partial text token
        stream.emit(chunk);
      },
    });

    return response.content;
  });

  await next();
});
```

**Note:** Streaming is only supported in Teams (desktop and web). The `streamingResponse` helper handles the Teams streaming protocol automatically. Mobile Teams clients receive the complete message after streaming finishes.

---

## MCP Client Plugin Integration

Connect your agent to any MCP-compatible tool server:

```typescript
import { App } from "@microsoft/teams.apps";
import { ChatPrompt } from "@microsoft/teams.ai";
import { OpenAIModel } from "@microsoft/teams.openai";
import { McpClientPlugin } from "@microsoft/teams.mcpclient";

const mcpPlugin = new McpClientPlugin({
  servers: [
    {
      name: "kyros-mcp",
      transport: "sse",
      url: process.env.KYROS_MCP_URL ?? "http://localhost:8052/sse",
      // Optional auth header:
      headers: {
        Authorization: `Bearer ${process.env.KYROS_MCP_TOKEN}`,
      },
    },
    {
      name: "filesystem-mcp",
      transport: "stdio",
      command: "npx",
      args: ["-y", "@modelcontextprotocol/server-filesystem", "/workspace"],
    },
  ],
});

const app = new App({
  adapter: { appId: process.env.BOT_ID!, appPassword: process.env.BOT_PASSWORD! },
  plugins: [mcpPlugin],
});

app.on("message", async (ctx, next) => {
  // MCP tools are automatically available to ChatPrompt
  const prompt = new ChatPrompt({
    instructions: "You have access to the KYROS knowledge base and file system tools.",
    model,
    tools: await mcpPlugin.getTools(), // Dynamically fetched from MCP servers
  });

  const response = await prompt.send(ctx.activity.text, {
    onToolCall: async (toolCall) => {
      return mcpPlugin.invoke(toolCall.function.name, JSON.parse(toolCall.function.arguments));
    },
  });

  await ctx.sendActivity(response.content);
  await next();
});
```

---

## A2A Plugin Integration

Orchestrate multiple specialized agents:

```typescript
import { A2APlugin, AgentCard } from "@microsoft/teams.a2a";

const a2aPlugin = new A2APlugin({
  agents: [
    {
      id: "hr-agent",
      name: "HR Specialist",
      description: "Handles leave requests, policy lookups, and HR data queries",
      endpoint: process.env.HR_AGENT_URL!,
      auth: { type: "bearer", token: process.env.HR_AGENT_TOKEN! },
    },
    {
      id: "it-agent",
      name: "IT Support Specialist",
      description: "Handles IT tickets, software requests, and access provisioning",
      endpoint: process.env.IT_AGENT_URL!,
      auth: { type: "bearer", token: process.env.IT_AGENT_TOKEN! },
    },
  ],
});

const app = new App({
  adapter: { appId: process.env.BOT_ID!, appPassword: process.env.BOT_PASSWORD! },
  plugins: [a2aPlugin],
});

app.on("message", async (ctx, next) => {
  const prompt = new ChatPrompt({
    instructions: `You are a router agent. Based on the user's request, delegate to the appropriate specialist agent.
- HR questions → hr-agent
- IT/tech questions → it-agent
Always relay the specialist's response back to the user.`,
    model,
    tools: a2aPlugin.getAgentTools(),
  });

  const response = await prompt.send(ctx.activity.text, {
    onToolCall: async (toolCall) => {
      return a2aPlugin.delegate(toolCall.function.name, JSON.parse(toolCall.function.arguments));
    },
  });

  await ctx.sendActivity(response.content);
  await next();
});
```

---

## Teams App Manifest v1.21+

Custom Engine Agents require manifest version `1.21` or higher, which adds the `customEngineAgents` array:

```json
{
  "$schema": "https://developer.microsoft.com/json-schemas/teams/v1.21/MicrosoftTeams.schema.json",
  "manifestVersion": "1.21",
  "version": "1.0.0",
  "id": "${{BOT_ID}}",
  "packageName": "com.contoso.custom-agent",
  "developer": {
    "name": "Contoso",
    "websiteUrl": "https://contoso.com",
    "privacyUrl": "https://contoso.com/privacy",
    "termsOfUseUrl": "https://contoso.com/terms"
  },
  "name": {
    "short": "Contoso Agent",
    "full": "Contoso Custom Engine Agent"
  },
  "description": {
    "short": "AI agent powered by custom LLM",
    "full": "An enterprise agent using a custom-hosted language model for HR and IT support."
  },
  "icons": {
    "outline": "outline.png",
    "color": "color.png"
  },
  "accentColor": "#0078D4",
  "bots": [
    {
      "botId": "${{BOT_ID}}",
      "scopes": ["personal", "team", "groupChat"],
      "supportsFiles": false,
      "isNotificationOnly": false,
      "commandLists": [
        {
          "scopes": ["personal"],
          "commands": [
            { "title": "Help", "description": "Show available commands" },
            { "title": "Leave balance", "description": "Check my leave balance" }
          ]
        }
      ]
    }
  ],
  "customEngineAgents": [
    {
      "id": "${{BOT_ID}}",
      "type": "bot"
    }
  ],
  "validDomains": [
    "*.contoso.com",
    "token.botframework.com"
  ],
  "webApplicationInfo": {
    "id": "${{AAD_APP_CLIENT_ID}}",
    "resource": "api://botid-${{BOT_ID}}"
  }
}
```

**Critical:** `customEngineAgents[0].id` **must match** the `botId` in the `bots` array. This links the bot registration to the custom engine declaration. Mismatch causes the agent to not appear in the M365 Copilot agent picker.

---

## Testing Tiers

| Tier | Environment | Method | Requirements |
|------|------------|--------|--------------|
| **Local — Agents Playground** | localhost | Teams Toolkit F5 / `teamsapp preview --local` | Teams Toolkit VS Code extension, ngrok or dev tunnel |
| **Teams Sideload** | Dev/staging Teams | Upload custom app `.zip` to Teams | Sideloading enabled in tenant, valid app manifest |
| **Production Azure** | Azure Bot Service | Teams Admin Center deployment | Azure subscription, Bot Service resource, app registration |

### Local Dev with Dev Tunnel

```bash
# Start dev tunnel (Teams Toolkit manages this automatically in F5)
devtunnel host -p 3978 --allow-anonymous

# Or use ngrok:
ngrok http 3978

# Set BOT_ENDPOINT in env/.env.local:
BOT_ENDPOINT=https://your-tunnel.devtunnels.ms
```

---

## Store Validation Requirements

Apps submitted to the Microsoft 365 App Store with custom engine agents must meet these requirements:

| # | Requirement | Details |
|---|-------------|---------|
| 1 | **AI label** | App must display "Powered by AI" label; agent must identify itself as AI when asked |
| 2 | **Feedback mechanism** | Users must be able to provide thumbs up/down feedback on AI responses |
| 3 | **Citations** | Responses from knowledge sources must include citations with links to source content |
| 4 | **Streaming** | Streaming responses recommended; if not implemented, first response must appear within 10 seconds |
| 5 | **Suggested prompts** | Agent must provide at least 3 conversation starters in the manifest |
| 6 | **Sensitivity labels** | Agent must respect Microsoft Purview sensitivity labels on content it accesses |
| 7 | **Responsible AI** | Must implement content filtering; cannot generate CSAM, violence, or harmful content |

### Implementing the Feedback Action

```typescript
// Register an Adaptive Card action for feedback
app.on("adaptiveCard/action", async (ctx, next) => {
  const action = ctx.activity.value;
  if (action.action.id === "feedback") {
    const { messageId, rating, comment } = action.action.data;
    await logFeedback({ messageId, rating, comment, userId: ctx.activity.from.id });
    await ctx.sendActivity("Thank you for your feedback!");
  }
  await next();
});

// Append to AI responses:
function buildResponseCard(content: string, messageId: string) {
  return {
    type: "AdaptiveCard",
    version: "1.5",
    body: [{ type: "TextBlock", text: content, wrap: true }],
    actions: [
      {
        type: "Action.Execute",
        title: "👍",
        verb: "feedback",
        data: { messageId, rating: 1 },
      },
      {
        type: "Action.Execute",
        title: "👎",
        verb: "feedback",
        data: { messageId, rating: -1 },
      },
    ],
  };
}
```

---

## Environment Variables

```bash
# env/.env.local

# Teams Bot Registration
BOT_ID=00000000-0000-0000-0000-000000000001
BOT_PASSWORD=your-bot-app-secret

# Azure Entra ID (for SSO)
AAD_APP_CLIENT_ID=00000000-0000-0000-0000-000000000002
AAD_APP_CLIENT_SECRET=your-aad-client-secret
AAD_APP_TENANT_ID=your-tenant-id

# LLM Provider (choose one)
AZURE_OPENAI_ENDPOINT=https://contoso.openai.azure.com/
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_KEY=your-azure-openai-key
# OPENAI_API_KEY=sk-...
# OLLAMA_BASE_URL=http://localhost:11434/v1

# App APIs
HR_API_URL=https://api.contoso.com/hr
HR_API_KEY=your-hr-api-key

# MCP Servers (optional)
KYROS_MCP_URL=http://localhost:8052/sse
KYROS_MCP_TOKEN=your-mcp-token

# A2A Agents (optional)
HR_AGENT_URL=https://hr-agent.contoso.com
HR_AGENT_TOKEN=your-hr-agent-token

# Server
PORT=3978
NODE_ENV=development
LOG_LEVEL=debug
```

---

## Key Patterns Summary

| Pattern | Implementation |
|---------|---------------|
| Single-turn Q&A | `ChatPrompt.send()` without history |
| Multi-turn conversation | `ChatPrompt` + history from `ConversationState` |
| Tool/function calling | `tools` array in `ChatPrompt` + `onToolCall` handler |
| Streaming | `ctx.streamingResponse()` + `onChunk` callback |
| MCP tools | `McpClientPlugin` + `mcpPlugin.getTools()` |
| Agent orchestration | `A2APlugin` + delegate pattern |
| Proactive messaging | `app.sendProactiveActivity()` with stored conversation reference |
| Adaptive Cards | `ctx.sendActivity()` with card attachment |
| SSO auth | `webApplicationInfo` in manifest + Bot SSO token exchange |
