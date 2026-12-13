"""
Graphify v3 — Knowledge Engine & Codebase Visualizer
=====================================================
Modes:
  tree  — Directory hierarchy (Mermaid graph)
  spec  — Markdown document relationships (Mermaid graph)
  code  — Code-level parsing: Python ast, C/C++ headers, premake dependencies (Mermaid graph)
  report — Generate GRAPH_REPORT.md (token-efficient architectural summary)
"""
import ast as python_ast
import json
import os
import re
import time
import argparse
import sys
from pathlib import Path

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    HAS_WATCHDOG = True
except ImportError:
    HAS_WATCHDOG = False

# ---------------------------------------------------------------------------
# Exclusion rules
# ---------------------------------------------------------------------------
EXCLUDE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "env",
    ".gemini", "logs", "dist", "build", "coverage", ".next", ".pytest_cache"
}
EXCLUDE_FILES = {
    "history.md", "README.md", "package-lock.json", "yarn.lock"
}
EXCLUDE_EXTS = {
    ".pyc", ".env", ".log", ".png", ".jpg", ".jpeg", ".ico", ".svg"
}

# ---------------------------------------------------------------------------
# Category styling
# ---------------------------------------------------------------------------
CATEGORIES = {
    "frontend": ["frontend", "public", "styles", "components", "pages", "ui", "assets", "shortcuts", "mcp-builder"],
    "backend": ["api", "server", "routes", "controllers", "backend", "nts"],
    "core": ["core", "ctester", "asirikuy", "tradingstrategies", "ordermanager", "symbolanalyzer"],
    "agent": ["agent_gateway", "skills", ".agent", "agents", "nexus", "hybrid_ai", "simulator", "debate", "soul"],
    "data": ["data", "db", "database", "models", "schema", "memory"],
    "config": ["config", ".github", "scripts", "deploy", "workflows", "patterns", "test"]
}

CLASS_DEFS = (
    "    classDef frontend fill:#d4ebf2,stroke:#005A9C,stroke-width:2px,color:#000",
    "    classDef backend fill:#d5f5e3,stroke:#1D8348,stroke-width:2px,color:#000",
    "    classDef core fill:#fce4ec,stroke:#c0392b,stroke-width:2px,color:#000",
    "    classDef agent fill:#e8daef,stroke:#6C3483,stroke-width:2px,color:#000",
    "    classDef data fill:#fdebd0,stroke:#d35400,stroke-width:2px,color:#000",
    "    classDef config fill:#f4f6f7,stroke:#5d6d7e,stroke-width:2px,color:#000",
    "    classDef general fill:#ffffff,stroke:#333333,stroke-width:1px,color:#000",
)


def determine_category(name: str) -> str:
    name_lower = name.lower()
    for cat, keywords in CATEGORIES.items():
        if any(kw in name_lower for kw in keywords):
            return cat
    return "general"


def sanitize_id(path_obj: Path, root_path: Path) -> str:
    try:
        rel = str(path_obj.relative_to(root_path)).replace("\\", "/").replace(" ", "_")
    except ValueError:
        rel = path_obj.name.replace(" ", "_")
    if rel == ".":
        return "root"
    return rel.replace("/", "_").replace(".", "_").replace("-", "_")


# ===================================================================
# MODE: tree  (v2 — unchanged logic)
# ===================================================================
def generate_mermaid_tree(target_dir: str, max_depth: int) -> str:
    root_path = Path(target_dir).resolve()
    if not root_path.exists() or not root_path.is_dir():
        return f"Error: Target directory '{target_dir}' does not exist."

    lines = ["graph LR"]
    lines.extend(CLASS_DEFS)

    nodes = {}
    edges = []

    def add_node(path_obj: Path, name: str, is_dir: bool):
        nid = sanitize_id(path_obj, root_path)
        if nid not in nodes:
            category = determine_category(name)
            shape = ("[", "]") if is_dir else ("(", ")")
            icon = "📁 " if is_dir else "📄 "
            nodes[nid] = f"    {nid}{shape[0]}\"{icon}{name}\"{shape[1]}:::{category}"
        return nid

    add_node(root_path, root_path.name or "root", True)

    def traverse(current_path: Path, current_depth: int):
        if current_depth > max_depth:
            return
        try:
            for entry in sorted(current_path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                if entry.name in EXCLUDE_DIRS or entry.name in EXCLUDE_FILES or entry.suffix in EXCLUDE_EXTS:
                    continue
                if entry.name.startswith(".") and entry.name != ".agent":
                    continue
                pid = sanitize_id(current_path, root_path)
                cid = add_node(entry, entry.name, entry.is_dir())
                edges.append(f"    {pid} --> {cid}")
                if entry.is_dir():
                    traverse(entry, current_depth + 1)
        except PermissionError:
            pass

    traverse(root_path, 1)
    lines.extend(nodes.values())
    lines.extend(edges)
    return "\n".join(lines)


# ===================================================================
# MODE: spec  (v2 — unchanged logic)
# ===================================================================
def generate_mermaid_spec(target_dir: str) -> str:
    root_path = Path(target_dir).resolve()
    lines = ["graph LR"]
    lines.extend([
        "    classDef spec fill:#fff4dd,stroke:#d4a017,stroke-width:2px,color:#000",
        "    classDef general fill:#ffffff,stroke:#333333,stroke-width:1px,color:#000"
    ])

    nodes = {}
    edges = []
    link_pattern = re.compile(r'\[\[(.*?)\]\]|\[.*?\]\((.*?\.md)\)')

    for md_file in root_path.rglob("*.md"):
        if md_file.name in EXCLUDE_FILES:
            continue
        nid = sanitize_id(md_file, root_path)
        nodes[nid] = f"    {nid}[\"📄 {md_file.name}\"]:::spec"
        try:
            content = md_file.read_text(encoding="utf-8", errors="replace")
            for heading in re.findall(r'^#{1,4}\s+(.*)', content, re.MULTILINE):
                hid = f"{nid}_{re.sub(r'[^a-zA-Z0-9]', '_', heading)}"
                nodes[hid] = f"    {hid}(\"📌 {heading}\"):::general"
                edges.append(f"    {nid} -. contains .-> {hid}")
            for wiki, md in link_pattern.findall(content):
                target_name = wiki or md
                target_name = target_name.split("/")[-1].split("#")[0]
                if target_name.endswith(".md"):
                    target_nid = target_name.replace(".", "_").replace("-", "_")
                    edges.append(f"    {nid} ==> {target_nid}")
        except Exception:
            pass

    lines.extend(nodes.values())
    lines.extend(edges)
    return "\n".join(lines)


# ===================================================================
# MODE: code  (v3 — NEW)
# ===================================================================

# ---------- Python AST parser ----------

def parse_python_file(filepath: Path):
    """Extract classes, functions, and imports using the ast module."""
    try:
        source = filepath.read_text(encoding="utf-8", errors="replace")
        tree = python_ast.parse(source, filename=str(filepath))
    except (SyntaxError, ValueError):
        return {"classes": [], "functions": [], "imports": []}

    classes = []
    functions = []
    imports = []

    for node in python_ast.iter_child_nodes(tree):
        if isinstance(node, python_ast.ClassDef):
            methods = [n.name for n in python_ast.iter_child_nodes(node)
                       if isinstance(n, (python_ast.FunctionDef, python_ast.AsyncFunctionDef))]
            classes.append({"name": node.name, "methods": methods, "line": node.lineno})
        elif isinstance(node, (python_ast.FunctionDef, python_ast.AsyncFunctionDef)):
            functions.append({"name": node.name, "line": node.lineno})
        elif isinstance(node, python_ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, python_ast.ImportFrom):
            if node.module:
                imports.append(node.module)

    return {"classes": classes, "functions": functions, "imports": imports}


def scan_python_files(target_dir: Path):
    """Scan all Python files and return structured data."""
    results = {}
    for py_file in target_dir.rglob("*.py"):
        if any(ex in py_file.parts for ex in EXCLUDE_DIRS):
            continue
        parsed = parse_python_file(py_file)
        if parsed["classes"] or parsed["functions"]:
            results[py_file] = parsed
    return results


# ---------- C/C++ header parser ----------

_RE_INCLUDE = re.compile(r'^\s*#include\s+[<"]([^>"]+)[>"]', re.MULTILINE)
_RE_FUNC = re.compile(
    r'^(?:extern\s+)?(?:static\s+)?(?:inline\s+)?'
    r'(?:const\s+)?(\w[\w\s*]+?)\s+(\w+)\s*\([^)]*\)\s*;',
    re.MULTILINE
)
_RE_STRUCT = re.compile(r'\btypedef\s+struct\s+\w*\s*\{[^}]*\}\s*(\w+)\s*;', re.DOTALL)
_RE_STRUCT_NAMED = re.compile(r'\bstruct\s+(\w+)\s*\{', re.MULTILINE)


def parse_c_header(filepath: Path):
    """Extract includes, function prototypes, and struct/typedef names from a C/C++ header."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {"includes": [], "functions": [], "structs": []}

    includes = _RE_INCLUDE.findall(content)
    functions = [m[1] for m in _RE_FUNC.findall(content)]
    structs = _RE_STRUCT.findall(content) + _RE_STRUCT_NAMED.findall(content)
    return {"includes": list(set(includes)), "functions": functions, "structs": list(set(structs))}


def scan_c_files(target_dir: Path):
    """Scan C/C++ headers and return structured data per module."""
    results = {}
    for ext in ("*.h", "*.hpp"):
        for header in target_dir.rglob(ext):
            if any(ex in header.parts for ex in EXCLUDE_DIRS):
                continue
            parsed = parse_c_header(header)
            if parsed["includes"] or parsed["functions"] or parsed["structs"]:
                results[header] = parsed
    return results


# ---------- Premake dependency parser ----------

_RE_PREMAKE_LINKS = re.compile(r'links\s*\{([^}]+)\}', re.DOTALL)
_RE_PREMAKE_PROJECT = re.compile(r'project\s*["\'](\w+)["\']')


def parse_premake_file(filepath: Path):
    """Extract project name and link dependencies from a premake4.lua."""
    try:
        content = filepath.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return None
    project_match = _RE_PREMAKE_PROJECT.search(content)
    project_name = project_match.group(1) if project_match else filepath.parent.name
    links = []
    for block in _RE_PREMAKE_LINKS.findall(content):
        links.extend(re.findall(r'["\'](\w+)["\']', block))
    return {"project": project_name, "links": links}


def scan_premake_files(target_dir: Path):
    results = {}
    for lua_file in target_dir.rglob("premake4.lua"):
        parsed = parse_premake_file(lua_file)
        if parsed:
            results[lua_file] = parsed
    return results


# ---------- Code mode Mermaid generation ----------

def generate_mermaid_code(target_dir: str, detail: str = "module") -> tuple:
    """Generate code-level Mermaid graph. Returns (mermaid_str, stats_dict)."""
    root_path = Path(target_dir).resolve()
    if not root_path.exists():
        return f"Error: '{target_dir}' does not exist.", {}

    lines = ["graph LR"]
    lines.extend(CLASS_DEFS)
    lines.append("    classDef pyfile fill:#fffde7,stroke:#f9a825,stroke-width:2px,color:#000")
    lines.append("    classDef cfile fill:#fce4ec,stroke:#c0392b,stroke-width:2px,color:#000")
    lines.append("    classDef premake fill:#e3f2fd,stroke:#1565c0,stroke-width:2px,color:#000")

    nodes = {}
    edges = []
    stats = {"python_files": 0, "python_classes": 0, "python_functions": 0,
             "c_headers": 0, "c_functions": 0, "c_structs": 0,
             "premake_modules": 0, "module_links": 0}

    def add(nid, label, cls):
        if nid not in nodes:
            nodes[nid] = f"    {nid}[\"{label}\"]:::{cls}"
        return nid

    # --- Premake modules (top-level dependency graph) ---
    premake_data = scan_premake_files(root_path)
    premake_projects = {}  # project_name -> nid
    for lua_path, info in premake_data.items():
        pname = info["project"]
        nid = f"pm_{sanitize_id(lua_path.parent, root_path)}"
        add(nid, f"📦 {pname}", "premake")
        premake_projects[pname] = nid
        stats["premake_modules"] += 1

    for lua_path, info in premake_data.items():
        src_nid = f"pm_{sanitize_id(lua_path.parent, root_path)}"
        for link in info["links"]:
            if link in premake_projects:
                edges.append(f"    {src_nid} --> {premake_projects[link]}")
                stats["module_links"] += 1

    # --- C/C++ headers ---
    c_data = scan_c_files(root_path)
    c_module_map = {}  # header filename -> nid (for include edges)
    for hpath, info in c_data.items():
        nid = f"c_{sanitize_id(hpath, root_path)}"
        func_count = len(info["functions"])
        struct_count = len(info["structs"])
        label_parts = [f"📋 {hpath.name}"]
        if func_count:
            label_parts.append(f"{func_count}fn")
        if struct_count:
            label_parts.append(f"{struct_count}st")
        add(nid, " ".join(label_parts), "cfile")
        c_module_map[hpath.name] = nid
        stats["c_headers"] += 1
        stats["c_functions"] += func_count
        stats["c_structs"] += struct_count

        # Link header to its premake module
        for pm_path, pm_info in premake_data.items():
            if hpath.is_relative_to(pm_path.parent):
                pm_nid = f"pm_{sanitize_id(pm_path.parent, root_path)}"
                edges.append(f"    {pm_nid} --> {nid}")
                break

    # Include-based edges between C headers
    for hpath, info in c_data.items():
        src_nid = c_module_map.get(hpath.name)
        if not src_nid:
            continue
        for inc in info["includes"]:
            inc_name = Path(inc).name
            tgt_nid = c_module_map.get(inc_name)
            if tgt_nid and tgt_nid != src_nid:
                edges.append(f"    {src_nid} -.-> {tgt_nid}")

    # --- Python files ---
    if detail == "module":
        # Group Python files by top-level directory
        py_data = scan_python_files(root_path)
        py_modules = {}  # top-dir name -> aggregated stats
        for pypath, info in py_data.items():
            try:
                rel = pypath.relative_to(root_path)
            except ValueError:
                continue
            top_dir = rel.parts[0] if len(rel.parts) > 1 else "root"
            if top_dir not in py_modules:
                py_modules[top_dir] = {"files": 0, "classes": 0, "functions": 0, "imports": set()}
            py_modules[top_dir]["files"] += 1
            py_modules[top_dir]["classes"] += len(info["classes"])
            py_modules[top_dir]["functions"] += len(info["functions"])
            py_modules[top_dir]["imports"].update(info["imports"])

        for mod_name, mstats in py_modules.items():
            nid = f"py_{sanitize_id(root_path / mod_name, root_path)}"
            label = f"🐍 {mod_name} ({mstats['files']}py {mstats['classes']}cls {mstats['functions']}fn)"
            add(nid, label, "pyfile")
            stats["python_files"] += mstats["files"]
            stats["python_classes"] += mstats["classes"]
            stats["python_functions"] += mstats["functions"]

        # Import-based edges between Python modules
        for mod_name, mstats in py_modules.items():
            src_nid = f"py_{sanitize_id(root_path / mod_name, root_path)}"
            for imp in mstats["imports"]:
                imp_top = imp.split(".")[0]
                if imp_top in py_modules and imp_top != mod_name:
                    tgt_nid = f"py_{sanitize_id(root_path / imp_top, root_path)}"
                    edge = f"    {src_nid} -.-> {tgt_nid}"
                    if edge not in edges:
                        edges.append(edge)
    else:
        # detail == "file": show individual files (for small target dirs)
        py_data = scan_python_files(root_path)
        for pypath, info in py_data.items():
            nid = f"py_{sanitize_id(pypath, root_path)}"
            cls_count = len(info["classes"])
            fn_count = len(info["functions"])
            label = f"🐍 {pypath.name}"
            if cls_count:
                label += f" {cls_count}cls"
            if fn_count:
                label += f" {fn_count}fn"
            add(nid, label, "pyfile")
            stats["python_files"] += 1
            stats["python_classes"] += cls_count
            stats["python_functions"] += fn_count

    lines.extend(nodes.values())
    lines.extend(edges)
    return "\n".join(lines), stats


# ===================================================================
# MODE: report  (v3 — GRAPH_REPORT.md)
# ===================================================================

def generate_report(target_dir: str) -> str:
    """Generate a token-efficient architectural summary."""
    root_path = Path(target_dir).resolve()
    sections = []
    sections.append(f"# GRAPH_REPORT — {root_path.name}")
    sections.append(f"Generated: {time.strftime('%Y-%m-%d %H:%M')}\n")

    # --- Premake module dependency map ---
    premake_data = scan_premake_files(root_path)
    if premake_data:
        sections.append("## C/C++ Module Dependencies (premake)\n")
        for lua_path, info in sorted(premake_data.items(), key=lambda x: x[1]["project"]):
            links_str = ", ".join(info["links"]) if info["links"] else "(none)"
            sections.append(f"- **{info['project']}** → {links_str}")
        sections.append("")

    # --- C/C++ public API surface ---
    c_data = scan_c_files(root_path)
    if c_data:
        # Group by module (parent directory)
        c_modules = {}
        for hpath, info in c_data.items():
            mod_name = hpath.parent.parent.name if hpath.parent.name in ("include", "src") else hpath.parent.name
            if mod_name not in c_modules:
                c_modules[mod_name] = {"headers": 0, "functions": [], "structs": []}
            c_modules[mod_name]["headers"] += 1
            c_modules[mod_name]["functions"].extend(info["functions"])
            c_modules[mod_name]["structs"].extend(info["structs"])

        sections.append("## C/C++ Modules\n")
        sections.append("| Module | Headers | Functions | Structs |")
        sections.append("|--------|---------|-----------|---------|")
        for mod, ms in sorted(c_modules.items()):
            sections.append(f"| {mod} | {ms['headers']} | {len(ms['functions'])} | {len(ms['structs'])} |")
        sections.append("")

        # Top functions per module (max 5 per module for token efficiency)
        sections.append("### Key Functions\n")
        for mod, ms in sorted(c_modules.items()):
            if ms["functions"]:
                top_fns = ms["functions"][:8]
                sections.append(f"- **{mod}**: `{'`, `'.join(top_fns)}`{'...' if len(ms['functions']) > 8 else ''}")
        sections.append("")

    # --- Python modules ---
    py_data = scan_python_files(root_path)
    if py_data:
        py_modules = {}
        for pypath, info in py_data.items():
            try:
                rel = pypath.relative_to(root_path)
            except ValueError:
                continue
            top_dir = rel.parts[0] if len(rel.parts) > 1 else "root"
            if top_dir not in py_modules:
                py_modules[top_dir] = {"files": 0, "classes": [], "top_functions": [], "imports": set()}
            py_modules[top_dir]["files"] += 1
            for cls in info["classes"]:
                py_modules[top_dir]["classes"].append(cls["name"])
            for fn in info["functions"]:
                py_modules[top_dir]["top_functions"].append(fn["name"])
            py_modules[top_dir]["imports"].update(info["imports"])

        sections.append("## Python Modules\n")
        sections.append("| Module | Files | Classes | Functions |")
        sections.append("|--------|-------|---------|-----------|")
        for mod, ms in sorted(py_modules.items(), key=lambda x: x[1]["files"], reverse=True):
            sections.append(f"| {mod} | {ms['files']} | {len(ms['classes'])} | {len(ms['top_functions'])} |")
        sections.append("")

        # Key classes per module
        sections.append("### Key Classes\n")
        for mod, ms in sorted(py_modules.items()):
            if ms["classes"]:
                top_cls = ms["classes"][:6]
                sections.append(f"- **{mod}**: `{'`, `'.join(top_cls)}`{'...' if len(ms['classes']) > 6 else ''}")
        sections.append("")

        # Cross-module imports (only internal)
        sections.append("### Internal Import Graph\n")
        for mod, ms in sorted(py_modules.items()):
            internal_imports = [imp.split(".")[0] for imp in ms["imports"]
                                if imp.split(".")[0] in py_modules and imp.split(".")[0] != mod]
            if internal_imports:
                sections.append(f"- **{mod}** → {', '.join(sorted(set(internal_imports)))}")
        sections.append("")

    # --- Stats summary ---
    total_py = sum(m["files"] for m in py_modules.values()) if py_data else 0
    total_c = len(c_data)
    total_premake = len(premake_data)
    sections.append("## Summary\n")
    sections.append(f"- **Python**: {total_py} files across {len(py_modules) if py_data else 0} modules")
    sections.append(f"- **C/C++ headers**: {total_c} across {len(c_modules) if c_data else 0} modules")
    sections.append(f"- **Premake build modules**: {total_premake}")

    return "\n".join(sections)


# ===================================================================
# Runner
# ===================================================================

def run_graphify(args):
    if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
        sys.stdout.reconfigure(encoding='utf-8')

    if args.mode == "report":
        report_content = generate_report(args.target_dir)
        report_path = Path(args.target_dir).resolve() / "GRAPH_REPORT.md"
        report_path.write_text(report_content, encoding="utf-8")
        print(f"Graphify saved report to {report_path}")
        print(report_content)
        return

    if args.mode == "code":
        mermaid_content, stats = generate_mermaid_code(args.target_dir, args.detail)
        stats_line = ", ".join(f"{k}: {v}" for k, v in stats.items() if v)
        if stats_line:
            print(f"[Graphify v3 code scan: {stats_line}]")
    elif args.mode == "spec":
        mermaid_content = generate_mermaid_spec(args.target_dir)
    else:
        mermaid_content = generate_mermaid_tree(args.target_dir, args.depth)

    payload = f"```mermaid\n{mermaid_content}\n```"
    if args.output_file:
        try:
            Path(args.output_file).write_text(mermaid_content, encoding="utf-8")
            print(f"Graphify saved map to {args.output_file}")
        except Exception as e:
            print(f"Error saving to {args.output_file}: {e}")
    print(payload)


class WatchHandler(FileSystemEventHandler):
    def __init__(self, args):
        self.args = args

    def on_modified(self, event):
        if not event.is_directory and not event.src_path.endswith(".mmd"):
            print(f"\nChange detected: {event.src_path}. Regenerating...")
            run_graphify(self.args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Graphify v3 — Knowledge Engine")
    parser.add_argument("--target_dir", type=str, default=".", help="Target directory")
    parser.add_argument("--depth", type=int, default=2, help="Depth for tree mode")
    parser.add_argument("--mode", type=str, choices=["tree", "spec", "code", "report"], default="tree",
                        help="Visualization mode")
    parser.add_argument("--detail", type=str, choices=["module", "file"], default="module",
                        help="Detail level for code mode: module (grouped) or file (individual)")
    parser.add_argument("--output_file", type=str, default="", help="Output .mmd file")
    parser.add_argument("--watch", action="store_true", help="Watch for changes")
    args = parser.parse_args()

    if args.watch:
        if not HAS_WATCHDOG:
            print("Error: 'watchdog' library not found. Run 'pip install watchdog'.")
            sys.exit(1)
        run_graphify(args)
        observer = Observer()
        observer.schedule(WatchHandler(args), args.target_dir, recursive=True)
        observer.start()
        print(f"Watching {args.target_dir}... (Ctrl+C to stop)")
        try:
            while True: time.sleep(1)
        except KeyboardInterrupt: observer.stop()
        observer.join()
    else:
        run_graphify(args)
