#!/usr/bin/env python3
"""Run the render pipeline's ``validate_assets.py`` when it is available.

The render pipeline owns ``renders/scripts/validate_assets.py`` (briefs, film
YAML, props manifest, PBR/HDRI checksums). Until that module lands — or on a
checkout that predates it — fall back to the repository validator so the hook
still checks YAML/JSON syntax and ``renders/config.yaml``.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
ASSETS_VALIDATOR = Path("renders/scripts/validate_assets.py")


def command_for(root: Path, extra_args: list[str]) -> list[str]:
    validator = root / ASSETS_VALIDATOR
    if validator.is_file():
        return [sys.executable, str(ASSETS_VALIDATOR), *extra_args]
    return [sys.executable, str(root / "scripts" / "tooling" / "validate_repo.py"), "--config-only", *extra_args]


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    command = command_for(REPO_ROOT, args)
    return subprocess.run(command, cwd=REPO_ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
