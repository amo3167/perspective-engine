---
name: document-architectural-decisions
description: Use when creating, reviewing, or searching Architecture Decision Records (ADRs). Supports both traditional multi-file ADRs and Y-Statement single-file logs. Auto-detects existing format on first use.
---

# Architecture Decision Records (ADRs) Framework

## Overview

Create exceptional Architecture Decision Records. You are an expert architecture consultant — capture the business and technical context clearly, explain the reasoning (not just the decision), acknowledge trade-offs explicitly, and write for a future reader.

## Format Auto-Detection

On first use, scan the repository for existing ADRs:
- **Traditional multi-file ADRs**: look for `adr/*.md`, `docs/adr/*.md`, or `doc/architecture/decisions/*.md`
- **Y-Statement logs**: look for `*decision-log.md`, `ADR.md`, or `decisions.md`

If both exist, prompt the user to choose the canonical format based on volume. Format is a repository-level convention — once chosen, all decisions follow the same pattern.

## Traditional ADR Format (multi-file)

Best for: major architectural decisions with long-term impact, complex trade-offs requiring detailed explanation.

```markdown
# ADR-NNNN: [Title]

**Status:** [Proposed | Accepted | Deprecated | Superseded]

**Date:** YYYY-MM-DD

**Context:**
[What is the issue we're addressing?]

**Decision:**
[What is the decision we're making?]

**Rationale:**
[Why did we make this decision? What alternatives were considered?]

**Consequences:**
[What becomes easier or harder because of this?]

**Verification:**
[How do we confirm the decision was implemented correctly?]
```

File naming: `NNNN-title-with-dashes.md` (e.g., `0001-use-postgres-for-events.md`)

## Y-Statement Format (single-file)

Best for: lightweight decision logging, tactical choices, rapid iteration.

```markdown
### YYYY-MM-DD: [Title]

In the context of **[context]**,  
facing **[concern]**,  
we decided for **[decision]**,  
to achieve **[quality/outcome]**,  
accepting **[downside/cost]**,  
over **[alternatives]**.
```

All decisions go in one file: `docs/decision-log.md` or `ADR.md`.

## Choosing Between Formats

| Factor | Traditional ADR | Y-Statement |
|--------|----------------|-------------|
| Detail level | High | Medium |
| Discovery | Browse filenames | Search/scan single file |
| Cross-referencing | File links | Section links |
| Version control diff clarity | Per-file | Line-based in one file |
| Best for | Infrastructure, data, security decisions | Feature flags, library choices, patterns |

## Quality Criteria

A good ADR:
- Captures the business/technical context clearly
- Explains the reasoning, not just the decision
- Names and evaluates at least two viable alternatives
- Acknowledges trade-offs explicitly — nothing is all upside
- Is written for a future reader who wasn't in the room
- Links to related decisions and implementation artifacts
- Has a clear status and knows what supersedes what

## Superseding Decisions

When replacing an existing decision:

### Traditional ADRs
```markdown
**Status:** Superseded by [ADR-NNNN](NNNN-title.md)
```

In the new ADR:
```markdown
**Context:**
Supersedes [ADR-MMMM](MMMM-title.md). [reason for change]
```

### Y-Statements
Add to the old entry:
```
*Superseded by [YYYY-MM-DD decision](#yyyy-mm-dd-new-title)*
```

## Searching Past Decisions

### For Y-Statement logs
- Search by keyword: `rg "concern|decision" docs/decision-log.md`
- Search by ID prefix: `rg "YYYY-MM" docs/decision-log.md`

### For Traditional ADRs
- Search by filename: `ls docs/adr/ | grep topic`
- Review number ranges for chronological context
- Check Rationale sections: `rg "Rationale" docs/adr/ -A 10`
- Follow related-decision links between ADRs

## Error Handling

| Situation | Action |
|-----------|--------|
| Missing ADR directory | Create it and seed with the first decision |
| Malformed existing ADR | Report what's missing, don't silently fix |
| Incomplete entry | Flag as incomplete, fill what you can, note gaps |
| Unclear status | Map to closest standard status, add explicit note about ambiguity |
| Duplicate decision | Link them in both directions, recommend which to supersede |

## External References

- https://adr.github.io/ — ADR community and tooling
- https://github.com/adr/madr — Markdown Architecture Decision Records template
- https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/ — AWS ADR guidance
- https://c4model.com — C4 model for supplementing ADRs with diagrams
