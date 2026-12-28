#!/usr/bin/env python3
"""Opt-in pre-push quick preview render.

Disabled by default so normal pushes stay fast. Enable with either::

    PRE_PUSH_RENDER=1 git push
    task setup:pre-push   # installs the hook (still opt-in via env var)

When enabled, renders a low-sample preview of changed models (or all models
if none detected) with Blender into ``renders/out/preview``.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.tooling.changed_models import changed_models, discover_models  # noqa: E402

DEFAULT_SCRIPT = "renders/scripts/render_model.py"
PREVIEW_OUTPUT = "renders/out/preview"


def _is_enabled() -> bool:
    return os.environ.get("PRE_PUSH_RENDER", "").strip().lower() in {"1", "true", "yes", "on"}


def render_command(blender: str, script: Path, model: str, output: str) -> list[str]:
    return [
        blender,
        "--background",
        "--factory-startup",
        "--python",
        str(script),
        "--",
        "--model",
        model,
        "--style",
        "clean",
        "--scene",
        "studio_clean",
        "--angles",
        "three_quarter",
        "--tier",
        "preview",
        "--samples",
        "8",
        "--resolution",
        "480",
        "--out",
        output,
    ]


def run_preview(root: Path, *, blender: str, script: Path, models: list[str], output: str, dry_run: bool) -> int:
    if not script.is_file():
        print(f"pre_push_preview: render script not found at {script}; skipping", file=sys.stderr)
        return 0
    if dry_run:
        for model in models:
            print(" ".join(render_command(blender, script, model, output)))
        return 0
    if shutil.which(blender) is None and not Path(blender).is_file():
        print(f"pre_push_preview: Blender executable not found ({blender}); skipping", file=sys.stderr)
        return 0
    failures = 0
    for model in models:
        command = render_command(blender, script, model, output)
        print(f"pre_push_preview: rendering preview for {model} ...", flush=True)
        result = subprocess.run(command, cwd=root, check=False)
        if result.returncode != 0:
            print(f"pre_push_preview: preview failed for {model} (exit {result.returncode})", file=sys.stderr)
            failures += 1
    return 1 if failures else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"), help="Blender executable")
    parser.add_argument(
        "--script", type=Path, default=None, help="Render pipeline script (default renders/scripts/render_model.py)"
    )
    parser.add_argument("--output", default=PREVIEW_OUTPUT, help="Output directory (relative to repo root)")
    parser.add_argument("--model", action="append", default=None, help="Model folder to preview (repeatable)")
    parser.add_argument("--base", default="", help="Base revision used to find changed models")
    parser.add_argument("--run", action="store_true", help="Force run regardless of PRE_PUSH_RENDER")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without rendering")
    parser.add_argument("--done", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.done:
        return 0
    if not (args.run or _is_enabled()):
        return 0
    script = args.script if args.script else args.root / DEFAULT_SCRIPT
    if args.model:
        models = args.model
    elif args.base and set(args.base) != {"0"}:
        try:
            models = changed_models(args.root, args.base, "HEAD")
        except RuntimeError:
            models = discover_models(args.root)
    else:
        models = discover_models(args.root)
    if not models:
        return 0
    return run_preview(
        args.root, blender=args.blender, script=script, models=models, output=args.output, dry_run=args.dry_run
    )


if __name__ == "__main__":
    raise SystemExit(main())
