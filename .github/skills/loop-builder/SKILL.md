---
name: loop-builder
description: >
  Build well-formed /loop prompts with all 5 safety gates baked in (max iterations,
  natural exit, timeout, quality bar, error handling). Use when the user wants to
  create a recurring loop, set up a poll/watch task, run something repeatedly until
  a condition is met, or says "help me build a loop", "create a loop", "write a loop
  prompt", "set up a watcher loop". Also trigger when the user describes a recurring
  check they want automated — even if they don't use the word "loop".
---

# Loop Builder

Builds `/loop` prompts with all 5 safety gates. Asks 4 questions, then outputs a
battle-tested prompt ready for `/loop <interval> <prompt>`.

## The 5 Gates Every Loop Needs

| Gate | Encoded as |
|------|-----------|
| 1. Max iterations | "If iteration N+ → timeout and STOP" |
| 2. Natural exit | "If SUCCESS → report and STOP" |
| 3. Per-iteration timeout | Interval minus buffer (e.g. 4m for 5m interval) |
| 4. Quality bar | Explicit success criteria, never vague "it works" |
| 5. Error/degraded | "If FAILURE → escalate and STOP", retry thresholds |

## Process

Ask these 4 questions **one at a time**. Confirm understanding after each before moving on.

### Q1: What are you watching?

"What check should run each iteration? Be specific — which tool/command/API, and what exactly should it look at?"

Captures: the per-iteration CHECK action.

Bad: "check if the system is healthy"
Good: "Run `system_control action=status` and `read_logs service=backend lines=100`"

### Q2: How do you know it's done?

"What specific signal means the loop has succeeded and should stop? What does
'good enough' output look like?"

Captures: Gate 2 (natural exit) + Gate 4 (quality bar).

Push back on vagueness: "What specifically would confirm that — a file existing,
an API field matching a value, a log line being absent?"

### Q3: How often, and when do you give up?

"Poll interval? And what's the max total time before giving up?"

Captures: Gate 1 (max iterations, computed) + Gate 3 (per-iteration timeout).

- If interval < 60s: warn about rate limits
- If max duration > 24h: remind loops don't survive session restarts unless
  CronCreate durable=true is used instead
- Compute max iterations = max_duration / interval

### Q4: What counts as failure?

"What errors or degraded states should stop the loop? Any retry thresholds
before escalating?"

Captures: Gate 5 (error handling).

Examples: "API returns error 3x in a row", "file has partial/corrupt data",
"service is down and won't restart"

## Assemble the Prompt

After all 4 answers, output this structure:

```
## Loop: <one-line summary>

**Interval:** <X> | **Max:** <N> iterations (<duration>) | **Timeout:** <Y> per check

### Check
<numbered action steps per iteration>

### Success (exit loop)
<specific conditions that mean done + quality bar>

### Failure (exit loop)
<hard-stop error conditions with thresholds>

### Instructions
1. Run every check listed above
2. If SUCCESS condition met → report result and STOP
3. If FAILURE condition met → report error and STOP
4. If iteration <N+1>+ → report "Timed out after <duration>" and STOP
5. Otherwise → brief status and continue
```

### Rules for the prompt

- Instructions numbered 1-5 map directly to the 5 gates
- "STOP" must appear in instructions 2, 3, and 4 — the LLM must see an explicit termination command
- If the task involves auto-fix (root cause + repair), add a **Failure (continue)** section between Success and Failure with the fix-then-recheck loop
- Keep each line actionable — the LLM reads this fresh each iteration with no memory of previous runs

## After Assembly

Ask: "Run this now, or save for later?"

- **Run now**: invoke `/loop <interval>` with the prompt
- **Save**: write to a file the user can reference later
