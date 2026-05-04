# Reinforcement & Learning Patterns for Agentic Systems

## The Core Loop

```
Execute → Feedback (HITL/gate/outcome) → Update proficiency →
  Detect patterns → Promote to code rules → Fewer LLM calls → Lower cost
```

## Signal Types

| Signal | Source | Score Range | Example |
|--------|--------|-------------|---------|
| hitl_approval | Human review | +0.5 to +1.0 | GK approved finding classification |
| hitl_rejection | Human review | -0.5 to -1.0 | GK rejected risk assessment |
| hitl_correction | Human teaches | -0.3 + correction data | GK corrected severity from High to Critical |
| gate_pass | Quality gate | +0.3 | Passed schema validation gate |
| gate_fail | Quality gate | -0.5 | Failed completeness gate |
| downstream_success | Agent chain | +0.2 | Next agent successfully used output |
| downstream_failure | Agent chain | -0.3 | Next agent couldn't use output |
| outcome_verified | Real-world | +0.5 to +1.0 | Assessment finding confirmed in production |
| pattern_validated | Reuse success | +0.1 | Promoted pattern produced correct result |
| pattern_invalidated | Reuse failure | -0.5 | Promoted pattern produced wrong result |

## Skill Proficiency Tracking

```sql
-- Updated on every reinforcement signal
skill_proficiency:
  agent_key + skill_name → unique row
  success_rate = successful / total_executions
  trend = improving | stable | declining (computed from last_7d vs last_30d)
  tier1_count / tier2_count / tier3_count → code vs AI ratio
```

## Pattern Promotion Pipeline

```
Step 1: DETECT — Same input→output pattern appears >10 times at Tier 3
Step 2: EXTRACT — Create pattern_library entry (status: candidate)
         - match_type: regex | keyword | fuzzy | template | rule
         - match_rule: the deterministic rule
         - output_template: what to return without LLM
Step 3: VALIDATE — Test candidate against last 20 Tier 3 results
         - accuracy > 0.95 → proceed
         - accuracy < 0.95 → reject or refine
Step 4: ACTIVATE — status: active, integrated into Tier 1/2 lookup
Step 5: MONITOR — Track accuracy in production
         - accuracy drops → status: deprecated, revert to Tier 3
```

## 4 AI Patterns (Mandatory)

### Pattern 1: Code-First, AI-Fallback
```
Input → Tier 1: Regex/deterministic (free, instant)     → confidence > 0.9 → DONE
        Tier 2: Keyword/fuzzy (cheap, fast)              → confidence > 0.7 → DONE
        Tier 3: LLM reasoning (expensive, 2-5s)          → only if Tiers 1&2 < 0.6
```

### Pattern 2: Validate-Before-Mutate
```
Code extract → Code check duplicates → AI generate → Code validate schema → Code apply → Code verify
```

### Pattern 3: Batch AI Requests
```
Collect N items (up to 10) → Single LLM call → Parse batch → Validate each
```

### Pattern 4: Async AI, Sync Code
```
User action → Code stores immediately → tokio::spawn AI background → Code updates on completion
```

## Cost Tracking

Every AI call logs:
- agent_key, skill_name
- resolution_tier (1=code, 2=fuzzy, 3=LLM)
- tokens_in, tokens_out, cost_usd
- latency_ms, cache_hit

Budget controls:
- Monthly budget with alert threshold (default 80%)
- Degradation threshold: switch to rule-based fallbacks
- Per-step cost visible in pipeline execution

## Memory Integration

```
Before execution:
  → Recall from short-term (current session)
  → Recall from long-term (relevant past insights, sorted by confidence × usefulness)
  → Recall from entity memory (known facts about entities in scope)
  → Inject top-K into agent context

After execution:
  → Store observations in short-term
  → On success: promote key insights to long-term (initial confidence)
  → On failure: store failure analysis for learning
```
