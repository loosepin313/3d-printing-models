#!/usr/bin/env python3
"""Run a render pipeline stage script with the engine it needs.

Blender entry points (any script that imports ``bpy``) are launched as::

    blender --background --factory-startup --python <script> -- <args>

Plain-Python entry points (asset generation, validation, scene specs) run under
the current interpreter, which is the uv-managed environment carrying
``litellm``, ``python-dotenv``, PyYAML and friends.

When Blender is not installed on the host, Blender stages fall back to the
``render`` service from ``compose.yaml`` so ``task`` still works on a machine
that only has Docker. The task runner passes all stage flags after ``--``.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
BPY_IMPORT = re.compile(
    r"^\s*(?:import\s+bpy\b|from\s+bpy(?:\.[A-Za-z_][\w]*)*\s+import\b)",
    re.MULTILINE,
)


def detect_engine(script: Path) -> str:
    """Return ``"blender"`` when the script imports ``bpy``, else ``"python"``."""
    try:
        source = script.read_text(encoding="utf-8")
    except OSError:
        return "python"
    return "blender" if BPY_IMPORT.search(source) else "python"


def resolve_engine(engine: str, script: Path) -> str:
    if engine in {"blender", "python"}:
        return engine
    return detect_engine(script)


def build_blender_command(script: str, args: list[str], blender: str = "blender") -> list[str]:
    return [blender, "--background", "--factory-startup", "--python", script, "--", *args]


def build_container_command(script: str, args: list[str], docker: str = "docker") -> list[str]:
    return [
        docker,
        "compose",
        "run",
        "--rm",
        "render",
        "blender",
        "--background",
        "--factory-startup",
        "--python",
        script,
        "--",
        *args,
    ]


def build_python_command(script: str, args: list[str], python: str | None = None) -> list[str]:
    return [python or sys.executable, script, *args]


def _which(command: str) -> str | None:
    if os.sep in command:
        return command if Path(command).is_file() else None
    return shutil.which(command)


def resolve_command(
    script: Path,
    args: list[str],
    *,
    engine: str = "auto",
    blender: str = "blender",
    docker: str = "docker",
    root: Path = REPO_ROOT,
) -> tuple[list[str], str]:
    """Build the command for ``script`` and return ``(command, mode)``.

    ``mode`` is ``"blender"`` (host Blender), ``"container"`` (compose fallback)
    or ``"python"``.
    """
    chosen = resolve_engine(engine, script)
    try:
        display_script = script.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        display_script = str(script)
    if chosen == "python":
        return build_python_command(display_script, args), "python"
    if _which(blender):
        return build_blender_command(display_script, args, blender=blender), "blender"
    if _which(docker):
        return build_container_command(display_script, args, docker=docker), "container"
    raise FileNotFoundError(
        f"neither Blender ({blender!r}) nor Docker ({docker!r}) is available; "
        "install Blender or use the dev container (task devcontainer)"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--script", required=True, type=Path, help="Stage entry point script")
    parser.add_argument(
        "--engine",
        choices=("auto", "blender", "python"),
        default="auto",
        help="Execution engine (default: detect bpy import)",
    )
    parser.add_argument("--blender", default=os.environ.get("BLENDER", "blender"), help="Blender executable")
    parser.add_argument("--docker", default=os.environ.get("DOCKER", "docker"), help="Docker executable")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    parser.add_argument("--dry-run", action="store_true", help="Print the command instead of running it")
    parser.add_argument("args", nargs=argparse.REMAINDER, help="Arguments passed to the stage script")
    parsed = parser.parse_args(argv)

    stage_args = list(parsed.args)
    if stage_args and stage_args[0] == "--":
        stage_args = stage_args[1:]

    script = parsed.script
    if not script.is_absolute():
        script = parsed.root / script
    if not script.is_file():
        print(f"Stage script not found: {parsed.script} (expected at {script})", file=sys.stderr)
        return 1

    try:
        command, mode = resolve_command(
            script,
            stage_args,
            engine=parsed.engine,
            blender=parsed.blender,
            docker=parsed.docker,
            root=parsed.root,
        )
    except FileNotFoundError as exc:
        print(f"Cannot run {parsed.script}: {exc}", file=sys.stderr)
        return 1

    if parsed.dry_run:
        print(" ".join(command))
        return 0

    if mode == "container":
        print(
            f"Blender ({parsed.blender}) not found locally; running {parsed.script} in the render container...",
            file=sys.stderr,
        )
    completed = subprocess.run(command, cwd=parsed.root, check=False)
    return completed.returncode


if __name__ == "__main__":
    raise SystemExit(main())
