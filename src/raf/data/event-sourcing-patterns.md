# Event Sourcing Patterns for Agentic Systems

## Core Pattern: Append-Only Events → Materialized State

```
User Action / Agent Action
    │
    ▼
  Event Created (INSERT into events table)
    │
    ├──► Materialized State Updated (computed from event)
    ├──► Reinforcement Signal Generated (if applicable)
    └──► Short-term Memory Updated (observation stored)
```

## Event Table Schema

```sql
CREATE TABLE events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id       TEXT UNIQUE NOT NULL DEFAULT (lower(hex(randomblob(16)))),
    event_type     TEXT NOT NULL,
    aggregate_type TEXT NOT NULL,
    aggregate_id   TEXT NOT NULL,
    agent_key      TEXT,
    crew_key       TEXT,
    payload        TEXT NOT NULL DEFAULT '{}',
    metadata       TEXT DEFAULT '{}',
    version        INTEGER NOT NULL DEFAULT 1,
    created_at     TEXT NOT NULL DEFAULT (datetime('now'))
);
```

## Event Type Taxonomy

| Category | Events |
|----------|--------|
| Mission | created, updated, completed |
| Engagement | created, phase_changed, completed, blocked |
| WorkOrder | created, assigned, started, completed, failed, retried |
| Action | started, completed, failed, cached |
| Gate | reached, approved, rejected, escalated |
| Agent | registered, status_changed, skill_invoked, error |
| Learning | feedback_received, pattern_promoted, confidence_calibrated |
| Cost | ai_call, budget_alert, degradation_triggered |
| Message | sent, delivered, acknowledged |

## State Rebuild (Event Replay)

```rust
pub async fn rebuild_state(pool: &DbPool) -> Result<()> {
    let conn = pool.get()?;
    // 1. Clear materialized tables
    // 2. Replay events in order
    // 3. Apply each event to rebuild state
    // State MUST match live state — if not, there's a bug
}
```

## CQRS Read/Write Separation

```
WRITE PATH:                          READ PATH:
Command → Validate → Event →         Query → Materialized Table → Response
         Store in events table                (pre-computed, fast)
```

## Optimistic Concurrency

```sql
-- Use version field to detect conflicts
UPDATE materialized_table SET ... WHERE aggregate_id = ? AND version = ?
-- If 0 rows affected: conflict detected, re-read and retry
```

## Key Rules

1. NEVER UPDATE or DELETE the events table
2. Materialized state can always be rebuilt from events
3. Event payload contains everything needed to apply the state change
4. Metadata carries correlation_id for tracing event chains
5. Version enables optimistic concurrency on materialized tables
