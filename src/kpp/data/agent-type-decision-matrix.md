# Agent Type Decision Matrix

## Three Agent Development Paths

| Criterion | Copilot Studio | Declarative Agent | Custom Engine Agent |
|-----------|---------------|-------------------|---------------------|
| **Approach** | Low-code visual authoring | Manifest + OpenAPI/MCP | Full code (TypeScript/C#) |
| **File Format** | YAML (`.mcs.yaml`) + JSON | JSON manifests + YAML schemas | TypeScript/C# + JSON manifest |
| **Orchestration** | Built-in (classic or generative) | Microsoft 365 Copilot AI | Developer-controlled (custom LLM) |
| **Tooling** | Copilot Studio web UI, PAC CLI | VS Code Teams Toolkit, CLI | Teams Toolkit, Azure SDK |
| **Hosting** | Microsoft-managed (Power Platform) | Microsoft 365 managed | Developer-hosted (Azure, custom) |
| **Channels** | Teams, Web, Mobile, Email, Telephony, etc. | Teams, Microsoft 365 Copilot | Teams, Web, custom channels |
| **Connector Access** | 1000+ Power Platform connectors | Via plugin actions (OpenAPI/MCP) | Via SDK plugins or direct API calls |
| **Source Control** | PAC CLI export/import; YAML files | Git-native (JSON/YAML files) | Git-native (full codebase) |
| **Testing** | Copilot Studio test pane, PAC validate | Teams Toolkit debug, M365 Dev Portal | Agents Playground, Teams sideload |
| **Feature Rollout** | Automatic (platform-managed) | M365 Copilot release cycle | Fully controlled by developer |
| **Proactive Messaging** | Yes (Power Automate trigger) | No (conversational only) | Yes (Bot Framework proactive API) |
| **Group/Channel Support** | Limited (Teams 1:1 and group) | No (personal chat only) | Yes (full Teams channel support) |
| **Store Publishing** | AppSource (certified connectors) | Microsoft 365 App Store | Microsoft 365 App Store / Azure Marketplace |
| **Cost** | Power Virtual Agents / Copilot Studio licensing per message | Requires Microsoft 365 Copilot license | Azure hosting costs + optional Copilot license |

---

## Decision Flowchart

```
START: What kind of agent are you building?
│
├─ Do you need a custom LLM (non-Microsoft, local model, fine-tuned)?
│   └─ Yes → Custom Engine Agent
│
├─ Do you need to extend Microsoft 365 Copilot experience?
│   (BizChat, M365 Copilot chat, Office apps)
│   └─ Yes → Declarative Agent
│
├─ Do you need 1000+ prebuilt Power Platform connectors?
│   (Salesforce, ServiceNow, SAP, SQL, SharePoint, etc.)
│   └─ Yes → Copilot Studio
│
├─ Do you need proactive messaging to users in Teams channels?
│   └─ Yes → Custom Engine Agent
│
├─ Is your team low-code / citizen developer profile?
│   └─ Yes → Copilot Studio
│
├─ Do you need deterministic, compliance-auditable conversation flows?
│   └─ Yes → Copilot Studio (Classic Orchestration)
│
├─ Is your primary deployment channel Microsoft 365 Copilot?
│   └─ Yes → Declarative Agent (simplest path)
│
├─ Do you need full control over LLM prompt, memory, and reasoning?
│   └─ Yes → Custom Engine Agent
│
└─ Default for general-purpose Teams bot?
    └─ Copilot Studio (broadest connector + channel coverage)
```

---

## Choose Copilot Studio When

- **Rapid development** is the priority — visual authoring without coding
- You need **Power Platform connectors** (Dataverse, SharePoint, SQL, SAP, Salesforce, and 1000+ others)
- The agent serves **multiple channels**: Teams, web chat, mobile, email, telephony, Facebook
- Business users or **citizen developers** will maintain the agent
- You need **Dataverse integration** (entity lookup, record create/update) without custom code
- The conversation flow must be **strictly controlled** (compliance, regulated industries) → use Classic Orchestration
- You want **built-in knowledge management** with SharePoint and file uploads
- You need **Power Automate flows** for multi-step automation as agent actions
- Deployment target is **internal Microsoft 365 tenant** (Teams + SharePoint + web)
- You want **integrated analytics** via the Copilot Studio dashboard

**Not ideal when:**
- You need a custom or self-hosted LLM
- You need to extend Microsoft 365 Copilot BizChat directly
- You need proactive messaging to Teams channels at scale
- You need full control over prompt engineering and memory

---

## Choose Declarative Agent When

- You want to **extend Microsoft 365 Copilot** (BizChat, M365 apps)
- Your organization already has **Microsoft 365 Copilot licenses**
- You need the **simplest deployment path** — manifest files, no infrastructure
- You want to surface **enterprise data** (SharePoint, OneDrive, Graph connectors, Dataverse) via AI
- You have existing **OpenAPI-documented APIs** to expose as plugins
- You want to leverage **Microsoft 365 Copilot's built-in capabilities**: code interpreter, graphic art, web search
- Source of truth is **SharePoint/OneDrive documents** with semantic search
- The agent must work **inside Office apps** (Word, Excel, Outlook suggested actions)
- You prefer **zero infrastructure** — Microsoft hosts everything
- You need **Teams Messages, Email, People, or Meetings** capability integration

**Not ideal when:**
- You need custom LLM or self-hosted model
- You need proactive messaging
- You need non-Microsoft connectors (no Power Platform connectors)
- You need complex multi-turn state management beyond what declarative instructions provide
- Users don't have M365 Copilot licenses

---

## Choose Custom Engine Agent When

- You need a **custom LLM** (Azure OpenAI fine-tuned, Ollama, vLLM, Cohere, Anthropic)
- You need **complete control** over prompting, memory, reasoning chain
- You're building a **sophisticated Teams bot** with proactive messaging, channel mentions, meeting bots
- You need **group chat and channel** participation in Teams
- You require **streaming responses** with custom UX
- You need **A2A (Agent-to-Agent)** orchestration — your agent calls other agents
- You're integrating **MCP servers** as tool providers
- You need **custom authentication** flows or complex token management
- Your organization needs **data sovereignty** — all processing on-premises or in your Azure tenant
- You need **custom adaptive cards** with complex interactivity (task modules, dialogs)
- You need to integrate with **non-Microsoft systems** without connector overhead
- Teams **Store publishing** is the goal (requires full app package)

**Not ideal when:**
- Speed of development is critical and team lacks TypeScript/C# skills
- You need 1000+ prebuilt connectors without custom code
- You want zero infrastructure responsibility

---

## Licensing Summary

| Capability | Copilot Studio | Declarative Agent | Custom Engine Agent |
|-----------|---------------|-------------------|---------------------|
| **Base requirement** | Power Virtual Agents / Copilot Studio license | Microsoft 365 Copilot license (E3/E5 + Copilot add-on) | Azure subscription (for hosting) |
| **Per-message billing** | Yes — billed per message session | No — included in M365 Copilot | No — pay for Azure compute |
| **Power Platform connectors** | Included (standard connectors) | Not available | Not available |
| **Premium connectors** | Additional cost | Not available | Not available |
| **LLM usage** | Microsoft-managed (included) | Microsoft-managed (included) | Developer-paid (Azure OpenAI, etc.) |
| **SharePoint knowledge** | Included | Included via OneDriveAndSharePoint capability | Must implement RAG manually |
| **Dataverse** | Included via connector | Via Dataverse capability (declarative) | Via custom connector or SDK |
| **Teams deployment** | Included | Included | Azure Bot Service required |
| **Store publishing** | Separate certification process | M365 App Store submission | M365 App Store + Azure Marketplace |
| **Development tools** | Copilot Studio UI (free) | VS Code + Teams Toolkit (free) | VS Code + Teams Toolkit (free) |

### License Estimation Guide

```
Copilot Studio:
  - 25,000 messages/month included in base license
  - Additional messages: ~$0.01 per message (approximate)
  - Evaluate: expected message volume × monthly average

Declarative Agent:
  - Requires M365 Copilot license per user (~$30/user/month)
  - No additional per-interaction charges
  - Evaluate: number of users that need the agent

Custom Engine Agent:
  - Azure hosting: varies by scale (App Service, Container Apps, AKS)
  - Azure OpenAI: pay per token (gpt-4o ~$5/1M input, $15/1M output)
  - Evaluate: token volume + infrastructure requirements
```

---

## Quick Reference Card

```
Need prebuilt connectors?       → Copilot Studio
Need M365 Copilot integration?  → Declarative Agent
Need custom LLM?                → Custom Engine Agent
Need proactive Teams messages?  → Custom Engine Agent
Low-code team?                  → Copilot Studio
No infrastructure budget?       → Declarative Agent (M365 Copilot) or Copilot Studio
Full developer team?            → Custom Engine Agent (most flexible)
Compliance/deterministic flows? → Copilot Studio Classic Orchestration
```
