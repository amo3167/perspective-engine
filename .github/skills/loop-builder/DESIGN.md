# loop-builder: Design Spec

**Date:** 2026-07-02
**Type:** Personal skill
**Status:** Approved

## Purpose

A skill that guides the user through building a well-formed `/loop` prompt with all 5 gates baked in. Solves the problem of writing loop prompts that lack exit conditions, error handling, or iteration caps — leading to loops that run away, never exit, or fail silently.

## The 5-Gate Framework

Derived from the proven pattern in `agent_gateway/agent_core.py`:

| Gate | Purpose | How it's encoded in the prompt |
|------|---------|-------------------------------|
| 1. Max Iterations | Hard cap, prevents infinite loops | "If iteration N+ → report timeout and STOP" |
| 2. Natural Exit | Loop knows when it's done | "If SUCCESS condition met → report and STOP" |
| 3. Timeout | Per-iteration, prevents hanging | Calculated from interval minus buffer (e.g. 4m for 5m interval) |
| 4. Quality | What "good enough" output looks like | Explicit success criteria, not vague "it works" |
| 5. Degraded/Error | Catches failures, retries, fallbacks | "If FAILURE condition → escalate and STOP" |

## User Flow (4 Questions)

1. **What are you watching?** → Defines the CHECK action per iteration
2. **How do you know it's done?** → Gates 2+4: success condition + quality bar
3. **How often + give up when?** → Gates 1+3: interval → max iterations, per-iteration timeout
4. **What counts as failure?** → Gate 5: error conditions, retry thresholds, fallback

## Output Format

```
## Loop: <one-line summary>
**Interval:** <X> | **Max:** <N> iterations (<duration>) | **Timeout:** <Y> per check

### Check
<action per iteration>

### Success (exit loop)
<natural exit + quality conditions>

### Failure — root cause + fix (continue)
<auto-fix steps, retry logic>

### Failure (exit loop)
<hard failure conditions that stop the loop>

### Instructions
1-6: numbered gate-encoded steps the LLM follows each iteration
```

## Edge Cases Handled

- Vague answers: skill pushes back with "What specifically would you check?"
- Very short intervals (< 60s): warns about rate limits
- Long durations (> 24h): warns loops don't survive session restarts
- Partial upfront answers: skips already-answered questions
- "Run now or save?" prompt after assembly

## Location

`C:\Users\amo31\.claude\skills\loop-builder\SKILL.md`

## Dependencies

None. Uses only built-in `/loop` command and the LLM's ability to follow numbered instructions.
