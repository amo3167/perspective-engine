# Shared dev skills

Generic coding skills (testing, code review, planning, git workflow, Python/Node/DB patterns, ...)
for coding agents (Copilot CLI) working in this repo, including Orca workers in a fresh worktree:
only tracked files reach a new worktree, so the pack is committed here.

- Orca bots do not load `.github/skills`, so these skills do not add to a bot's skill-prompt budget.
- Skills that the repo already defines itself (same folder name under `.github`, `.claude`,
  `.agents` or `.codex` `skills/`) are not overwritten.
- The master copy is `C:\Users\amo31\skills-dev-pack\skills`; the same pack is committed to every
  code repo's `.github/skills/`. Edit the master and re-sync (`sync-to-repo.ps1`) rather than
  editing one repo's copy.
