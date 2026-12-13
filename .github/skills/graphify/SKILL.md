---
name: graphify
description: >
  Graphify v3 Knowledge Engine. Generates Mermaid diagrams and architectural reports
  of the codebase including Python (ast-parsed), C/C++ headers, and premake build
  dependencies. Parses classes, functions, structs, includes, and module link graphs.
  Use when the user asks for architecture visualization, dependency mapping, codebase
  graphs, or an architectural summary report.
  Parameters: target_dir (str, directory to scan relative to project root, default '.'),
  mode (str, one of tree/spec/code/report, default 'tree'),
  depth (int, max depth for tree mode, default 2),
  detail (str, detail level for code mode: module or file, default 'module'),
  output_file (str, optional filename to save mermaid output, default '').

  1. 'tree' mode shows directory hierarchy with category coloring.
  2. 'spec' mode shows markdown document relationships and headings.
  3. 'code' mode shows Python modules (ast-parsed classes/functions), C/C++ headers
     (functions/structs), and premake build dependencies as a Mermaid graph.
  4. 'report' mode generates GRAPH_REPORT.md ÃƒÂ¢Ã¢â€šÂ¬Ã¢â‚¬Â a token-efficient summary with module
     tables, key functions, internal import graphs, and C build dependency chains.
  5. For the core/ directory (C/C++ trading engine), use --mode code --target_dir core
     to see the module dependency graph from premake4.lua files.
  6. Use --mode report to generate the full architectural summary for Nexus context.
---

# Graphify v3 Skill

Runs `graphify_core.py` to crawl the target directory and output Mermaid diagrams
or an architectural report.

## Usage
```python
python .agent/skills/graphify/scripts/graphify_core.py --target_dir . --mode tree --depth 2
```

### Modes

| Mode | Description |
|------|-------------|
| `tree` | Directory hierarchy (default) |
| `spec` | Markdown document relationships |
| `code` | Code-level: Python ast + C/C++ headers + premake deps |
| `report` | Generate GRAPH_REPORT.md (token-efficient summary) |

### Examples

```bash
# Full codebase tree
python .agent/skills/graphify/scripts/graphify_core.py --mode tree --depth 3

# C/C++ core module dependencies
python .agent/skills/graphify/scripts/graphify_core.py --target_dir core --mode code

# Code graph with file-level detail (for small dirs)
python .agent/skills/graphify/scripts/graphify_core.py --target_dir agent_gateway --mode code --detail file

# Generate architectural report
python .agent/skills/graphify/scripts/graphify_core.py --mode report
```
