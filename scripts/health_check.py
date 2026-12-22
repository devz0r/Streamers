"""What needs tidying: unused code, stray files, oversized files, compile errors.

    python scripts/health_check.py

Offline and read-only; it reports, it changes nothing. A name counts as used
when it appears anywhere else in the tracked Python (so a hit is a lead to
check, not proof). HANDOFF.md, "Keeping the code healthy".
"""

from __future__ import annotations

import ast
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BIG_KB = 8000
STRAY = re.compile(r"\.(tmp|bak|orig|rej|swp)$|(^|/)\.env$|~$")


def unused(sources: dict[str, str]) -> list[str]:
    """Top-level imports and functions in src/ whose name appears nowhere else."""
    words = Counter(w for text in sources.values() for w in re.findall(r"\w+", text))
    out = []
    for name, text in sources.items():
        if not name.startswith("src/"):
            continue
        tree, here, lines = ast.parse(text), Counter(re.findall(r"\w+", text)), text.splitlines()
        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)) and not name.endswith("__init__.py"):
                for a in node.names:
                    local = (a.asname or a.name).split(".")[0]
                    if local != "annotations" and here[local] == 1 and "noqa" not in lines[node.lineno - 1]:
                        out.append(f"unused import {local} ({name}:{node.lineno})")
        for node in ast.walk(tree):
            if (isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and words[node.name] == 1
                    and not node.decorator_list and not node.name.startswith("__")):
                out.append(f"unused function {node.name} ({name}:{node.lineno})")
    return out


def main() -> int:
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    files = [f for f in files if f and (ROOT / f).is_file()]
    found = [f"stray file {f}" for f in files if STRAY.search(f)]
    found += [f"large file {f} ({(ROOT / f).stat().st_size // 1024} KB)" for f in files
              if (ROOT / f).stat().st_size > BIG_KB * 1024]
    sources = {}
    for f in files:
        if f.endswith(".py"):
            text = (ROOT / f).read_text(encoding="utf-8")
            try:
                ast.parse(text)
                sources[f] = text
            except SyntaxError as exc:
                found.append(f"does not parse {f}:{exc.lineno}")
    found += unused(sources)
    print("\n".join(found) if found else "nothing to tidy")
    return 0


if __name__ == "__main__":
    sys.exit(main())
