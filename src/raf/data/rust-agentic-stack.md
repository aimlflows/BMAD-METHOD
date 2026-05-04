# Rust Agentic Stack Reference

## Core Crates (Production Dependencies)

| Crate | Version | Purpose | Category |
|-------|---------|---------|----------|
| axum | 0.8+ | Web framework (macros feature) | Web |
| tokio | 1 | Async runtime (full features) | Runtime |
| tower | 0.5 | Middleware layer | Web |
| tower-http | 0.6 | CORS, tracing, rate limiting | Web |
| rusqlite | 0.32+ | SQLite (bundled + vtab for FTS5) | Database |
| r2d2 | 0.8 | Connection pooling | Database |
| r2d2_sqlite | 0.25 | SQLite pool adapter | Database |
| serde | 1 | Serialization (derive feature) | Data |
| serde_json | 1 | JSON serialization | Data |
| toml | 0.8 | Config file parsing | Config |
| reqwest | 0.12 | HTTP client for LLM APIs (json feature) | HTTP |
| tracing | 0.1 | Structured logging | Observability |
| tracing-subscriber | 0.3 | Log formatting (env-filter feature) | Observability |
| chrono | 0.4 | Timestamps (serde feature) | Utility |
| uuid | 1 | Unique IDs (v4 + serde features) | Utility |
| thiserror | 2 | Typed error definitions | Error |
| anyhow | 1 | Application error handling | Error |
| async-trait | 0.1 | Async methods on trait objects | Async |
| tokio-util | 0.7 | Async utilities | Async |

## Optional Crates

| Crate | Purpose | When to Use |
|-------|---------|-------------|
| rig-core | Multi-provider LLM abstraction | When supporting >1 LLM provider |
| cqrs-es + sqlite-es | Event sourcing framework | When preferring library over custom |
| opentelemetry | Distributed tracing | When integrating with external observability |
| regex | Pattern matching | For Tier 1 pattern library rules |
| fuzzy-matcher | Fuzzy string matching | For Tier 2 pattern library rules |

## Frontend Stack (Phase G — separate package.json)

| Package | Purpose |
|---------|---------|
| React 19 | UI framework |
| Vite | Build tool + dev server |
| TypeScript | Type safety |
| TanStack Query v5 | Server state management |
| shadcn/ui | Component library |
| Tailwind CSS | Utility-first styling |
| recharts / tremor | Data visualization |

## Ecosystem References (Learn From, Don't Depend On)

| Resource | URL | Why |
|----------|-----|-----|
| awesome-rust | https://github.com/rust-unofficial/awesome-rust | Master Rust crate catalog |
| awesome-rust-llm | https://github.com/jondot/awesome-rust-llm | AI/LLM-specific Rust crates |
| best-of-ml-rust | https://github.com/e-tornike/best-of-ml-rust | Ranked ML crate list |
| Rig framework | https://github.com/0xPlaygrounds/rig | Agent design patterns in Rust |
| AutoAgents | https://github.com/liquidos-ai/AutoAgents | Multi-agent framework reference |
| swarms-rs | https://crates.io/crates/swarms-rs | Swarm orchestration patterns |
| TensorZero | https://github.com/tensorzero/tensorzero | LLM observability + optimization |
| burn | https://github.com/tracel-ai/burn | Deep learning framework (if needed) |
| candle | https://github.com/huggingface/candle | Minimalist ML (huggingface) |

## SQLite Pragmas (Required)

```sql
PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;
PRAGMA cache_size = -20000;       -- 20MB
PRAGMA temp_store = MEMORY;
PRAGMA mmap_size = 268435456;     -- 256MB
```

## Cargo.toml Template

```toml
[package]
name = "engine-name"
version = "0.1.0"
edition = "2021"

[dependencies]
axum = { version = "0.8", features = ["macros"] }
tokio = { version = "1", features = ["full"] }
tower = "0.5"
tower-http = { version = "0.6", features = ["cors", "trace"] }
rusqlite = { version = "0.32", features = ["bundled", "vtab"] }
r2d2 = "0.8"
r2d2_sqlite = "0.25"
serde = { version = "1", features = ["derive"] }
serde_json = "1"
toml = "0.8"
reqwest = { version = "0.12", features = ["json"] }
tracing = "0.1"
tracing-subscriber = { version = "0.3", features = ["env-filter"] }
chrono = { version = "0.4", features = ["serde"] }
uuid = { version = "1", features = ["v4", "serde"] }
thiserror = "2"
anyhow = "1"
async-trait = "0.1"
tokio-util = "0.7"
```
