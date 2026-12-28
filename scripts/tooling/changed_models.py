#!/usr/bin/env python3
"""Detect model folders changed between two git revisions (for CI rendering).

Models are top-level directories containing STL files. Prints changed model
folder names, one per line. Use ``--all`` to list every model (e.g. for
workflow_dispatch, tags or when the base revision is unavailable).
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {
    ".git",
    ".github",
    ".devcontainer",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "renders",
    "scripts",
    "tests",
    "docker",
    "docs",
}


def discover_models(root: Path) -> list[str]:
    models: list[str] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name in SKIP_DIRS or child.name.startswith("."):
            continue
        if any(child.glob("*.stl")):
            models.append(child.name)
    return models


def git_diff_names(root: Path, base: str, head: str) -> list[str]:
    result = subprocess.run(
        ["git", "-C", str(root), "diff", "--name-only", f"{base}...{head}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        result = subprocess.run(
            ["git", "-C", str(root), "diff", "--name-only", base, head],
            capture_output=True,
            text=True,
            check=False,
        )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git diff failed against {base}..{head}")
    return [line.strip() for line in result.stdout.splitlines() if line.strip()]


def changed_models(root: Path, base: str, head: str) -> list[str]:
    known = set(discover_models(root))
    changed: set[str] = set()
    for path in git_diff_names(root, base, head):
        parts = Path(path).parts
        if len(parts) >= 2 and parts[0] in known and Path(path).suffix.lower() == ".stl":
            changed.add(parts[0])
    return sorted(changed)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    parser.add_argument("--base", default="", help="Base revision (e.g. origin/main or a commit SHA)")
    parser.add_argument("--head", default="HEAD", help="Head revision")
    parser.add_argument("--all", action="store_true", help="Print every model folder")
    args = parser.parse_args(argv)
    if args.all or not args.base or set(args.base) == {"0"}:
        models = discover_models(args.root)
    else:
        try:
            models = changed_models(args.root, args.base, args.head)
        except RuntimeError as exc:
            print(f"changed_models: {exc}; falling back to all models", file=sys.stderr)
            models = discover_models(args.root)
    for model in models:
        print(model)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
