# BMRAF: Rust Agentic Framework Module

Build event-sourced, self-learning agent engines in Rust with plugin architecture,
3-layer memory, reinforcement feedback loops, and cost-optimized AI integration.

## What This Module Does

RAF provides a team of 6 specialized BMAD agents for building Rust-based agentic
framework projects. The agents encode proven architectural patterns from the PIrust
reference architecture — event sourcing, trait-based plugins, 3-layer memory, and
the reinforcement loop that makes agents smarter over time.

## Agents

| Agent | Name | Role |
|-------|------|------|
| `kio-raf-orchestrator` | Cargo Master | Coordinates team, processes backlog, tracks phases |
| `kio-raf-architect` | Ferris Forge | Event store design, trait hierarchy, memory architecture |
| `kio-raf-developer` | Crab Runner | Rust implementation, Axum/Tokio/SQLite, plugin development |
| `kio-raf-analyst` | Crate Scout | Ecosystem research, crate evaluation, requirements mapping |
| `kio-raf-qa` | Clippy Guard | Event sourcing validation, reinforcement testing, cargo test |
| `kio-raf-scrum-master` | Sprint Crab | Phase tracking (A-H), sprint planning, blocker management |

## Core Architecture Encoded

1. **Event Sourcing** — Append-only events as single source of truth, materialized state views
2. **Plugin System** — Agent, Crew, Skill, Tool, Procedure traits + TOML config
3. **3-Layer Memory** — Short-term (session), Long-term (FTS5), Entity (knowledge base)
4. **Reinforcement Loop** — Execute → Feedback → Proficiency → Pattern Promotion → Cost Reduction
5. **Code-Maximized** — 80% deterministic code, 20% AI, 4 mandatory AI patterns
6. **Database Isolation** — Engine owns its DB, imports are read-only, downstream sync optional

## Knowledge Base

| File | Content |
|------|---------|
| `rust-agentic-stack.md` | Core crates, Cargo.toml template, ecosystem references |
| `event-sourcing-patterns.md` | Event store schema, CQRS patterns, state rebuild |
| `reinforcement-patterns.md` | Feedback signals, skill proficiency, pattern promotion pipeline |

## When to Use This Module

- Building a new Rust-based agent orchestration engine
- Adding agents/skills/pipelines to an existing Rust agentic project
- Designing event-sourced data layers for agent state management
- Implementing reinforcement feedback loops for agent self-improvement
- Evaluating Rust crates for AI/ML/agent use cases

## Reference Architecture

Based on the PIrust (PI Engine) project:
- **Stack:** Axum + Tokio + rusqlite + r2d2
- **Database:** SQLite (WAL mode, event-sourced, 21 tables)
- **Frontend:** React + Vite + shadcn/ui (independent design, same stack)
- **AI:** Claude (OAuth), with Tier 1/2/3 resolution and pattern promotion
- **Phases:** A (scaffold) → B (registry) → C (modules) → D (KPI) → E (sync) → F (memory+learning) → G (dashboard) → H (integration)
