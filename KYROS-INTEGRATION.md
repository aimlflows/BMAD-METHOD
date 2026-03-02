# BMAD Integration with KYROS

**BMAD Version:** 6.0.3 (upgraded 2026-02-26 from v6.0.0-Beta.4)

This directory contains the BMAD-METHOD repository, integrated with KYROS for AI-driven development workflows.

## How It Works

```
┌─────────────────────────────────────────────────────────────────────────────┐
│  kyros-mcp Container (Port 8052)                                             │
│                                                                              │
│  ┌─────────────────────────────────────────────────────────────────────────┐ │
│  │  agent_loader.py                                                        │ │
│  │    ↓ scans on startup                                                   │ │
│  │  /app/bmad/src/*/agents/*.agent.yaml  (ALL modules)                     │ │
│  │    ↓ parses into                                                        │ │
│  │  KioAgent objects (persona, role, principles, module, critical_actions) │ │
│  │    ↓ used by                                                            │ │
│  │  kio_invoke_agent(), kio_orchestrate(), kio_list_agents()               │ │
│  └─────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                               ↑
                    Volume mount from host:
                    ./bmad:/app/bmad:ro
```

## Installed Modules

| Module | Code | Description | Agents |
|--------|------|-------------|--------|
| **BMM** | bmm | Core SDLC (Build More Method) | analyst, architect, dev, pm, sm, qa, ux-designer, solo-dev |
| **KPP** | kpp | KYROS Power Platform | pp-analyst, pp-architect, pp-developer, pp-qa, pp-scrum-master, pp-orchestrator |
| **GDS** | gds | Game Dev Studio | game-architect, game-designer, game-dev, game-qa, game-scrum-master, game-solo-dev |
| **TEA** | tea | Test Architect | tea (specialist) |
| **CIS** | cis | CI/CD & Infrastructure | 12 CI/CD agents |
| **BMB** | bmb | BMad Builder (meta-tool) | bmb (module creation workflows) |
| **KYROS** | kyros | KYROS-specific | kio-orchestrator, kio-consultant |

## Editing Agents

### Option 1: Edit Files (Recommended for version control)

1. Edit YAML files in `bmad/src/{module}/agents/`:
   ```
   # BMM (Core SDLC)
   bmad/src/bmm/agents/analyst.agent.yaml    → kio-analyst
   bmad/src/bmm/agents/architect.agent.yaml  → kio-architect
   bmad/src/bmm/agents/dev.agent.yaml        → kio-dev
   bmad/src/bmm/agents/pm.agent.yaml         → kio-pm
   bmad/src/bmm/agents/sm.agent.yaml         → kio-sm
   bmad/src/bmm/agents/qa.agent.yaml         → kio-qa

   # KPP (Power Platform)
   bmad/src/kpp/agents/pp-analyst.agent.yaml      → kio-pp-analyst
   bmad/src/kpp/agents/pp-architect.agent.yaml     → kio-pp-architect
   bmad/src/kpp/agents/pp-developer.agent.yaml     → kio-pp-developer
   bmad/src/kpp/agents/pp-qa.agent.yaml            → kio-pp-qa
   bmad/src/kpp/agents/pp-scrum-master.agent.yaml  → kio-pp-scrum-master
   bmad/src/kpp/agents/pp-orchestrator.agent.yaml  → kio-pp-orchestrator
   ```

2. Restart the container:
   ```bash
   docker compose restart kyros-mcp
   ```

3. Verify changes:
   ```bash
   docker exec -i kyros-mcp python -c "from agent_loader import init_agent_loader; l = init_agent_loader(); print(l.list_agents())"
   ```

### Option 2: Edit in Database (Instant changes)

1. Open Supabase Studio: http://localhost:3000
2. Navigate to `kb_nodes` table
3. Find rows where `type = 'AGENT_PROMPT'`
4. Edit the `content` (system prompt) or `metadata` (agent config)
5. Changes take effect immediately (no restart needed)

## Agent YAML Structure

```yaml
agent:
  metadata:
    id: "_bmad/bmm/agents/analyst.md"
    name: Mary                      # Display name
    title: Business Analyst         # Role title
    icon: 📊                        # Emoji icon
    module: bmm

  persona:
    role: Strategic Business Analyst + Requirements Expert
    identity: |
      Senior analyst with deep expertise in market research,
      competitive analysis, and requirements elicitation.
    communication_style: |
      Speaks with the excitement of a treasure hunter -
      thrilled by every clue, energized when patterns emerge.
    principles: |
      - Channel expert business analysis frameworks
      - Articulate requirements with absolute precision

  critical_actions:              # Optional - specific behaviors
    - "READ the entire story file BEFORE any implementation"
    - "Execute tasks IN ORDER as written"

  menu:                          # Workflow triggers (for IDE integration)
    - trigger: BP
      exec: "path/to/workflow.md"
      description: "[BP] Brainstorm Project"
```

## Available MCP Tools

| Tool | Description |
|------|-------------|
| `kio_list_agents()` | List all loaded BMAD agents |
| `kio_invoke_agent(agent_id, task)` | Invoke a specific agent |
| `kio_orchestrate(task, agents=[...])` | Multi-agent workflow |

## Example Usage (via Claude Code MCP)

```
# List all agents (shows module in brackets)
kio_list_agents()
# → kio-analyst: 📊 Mary - Business Analyst [bmm]
# → kio-pp-developer: ⚡ Platform Runner - Power Platform Developer [kpp]
# → ...

# Invoke BMM agent
kio_invoke_agent("kio-analyst", "Analyze requirements for user login feature")

# Invoke KPP agent
kio_invoke_agent("kio-pp-developer", "Create a Dataverse entity for tracking projects")

# Multi-agent orchestration (cross-module!)
kio_orchestrate("Design API", agents=["kio-architect", "kio-pp-architect"])

# Power Platform team orchestration
kio_orchestrate("Build SDLC Security Portal", agents=["kio-pp-analyst", "kio-pp-architect", "kio-pp-developer", "kio-pp-qa"])
```

## LLM Configuration

The agents use whatever LLM is configured via `LLM_PROVIDER`:

| Provider | Setting | Notes |
|----------|---------|-------|
| **none** (default) | `LLM_PROVIDER=none` | Returns prompt for Claude Code to handle |
| **ollama** | `LLM_PROVIDER=ollama` | Free, local, requires model download |
| **openai** | `LLM_PROVIDER=openai` | Requires `OPENAI_API_KEY` |
| **gemini** | `LLM_PROVIDER=gemini` | Requires `GEMINI_API_KEY` |
| **claude** | `LLM_PROVIDER=claude` | Requires `ANTHROPIC_API_KEY` |

## Files Changed for Integration

| File | Purpose |
|------|---------|
| `containers/mcp-servers/kyros-mcp/agent_loader.py` | Loads BMAD YAML → KioAgent objects |
| `containers/mcp-servers/kyros-mcp/server.py` | MCP tools using loaded agents |
| `containers/mcp-servers/kyros-mcp/Dockerfile` | Added pyyaml, agent_loader.py |
| `docker-compose.yml` | Mount `./bmad:/app/bmad:ro` |

## Troubleshooting

### Agents not loading
```bash
# Check container logs
docker compose logs kyros-mcp | grep -i "agent"

# Verify mount - check all modules
docker exec kyros-mcp ls -la /app/bmad/src/bmm/agents/
docker exec kyros-mcp ls -la /app/bmad/src/kpp/agents/
```

### Changes not reflected
```bash
# Rebuild and restart
docker compose up -d --build kyros-mcp
```

### Test agent parsing
```bash
docker exec -i kyros-mcp python -c "
from agent_loader import init_agent_loader
loader = init_agent_loader()
agent = loader.get_agent('kio-analyst')
print(agent.to_system_prompt())
"
```
