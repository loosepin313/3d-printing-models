#!/usr/bin/env python3
"""Reject generated render artifacts from being committed.

Curated gallery files under ``renders/gallery/`` are allowed; everything else
under ``renders/`` (renders/out, scratch blends, preview images) is ignored.
"""

from __future__ import annotations

import argparse
import sys

ALLOWED_PREFIXES = ("renders/gallery/", "renders/assets/")
BLOCKED_PREFIXES = ("renders/out/", "renders/build/")
BLOCKED_SUFFIXES = (".blend", ".blend1", ".blend2", ".exr")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")


def check_paths(paths: list[str]) -> list[str]:
    errors: list[str] = []
    for raw in paths:
        path = raw.replace("\\", "/")
        while path.startswith("./"):
            path = path[2:]
        if not path:
            continue
        if any(path.startswith(prefix) for prefix in ALLOWED_PREFIXES):
            continue
        lower = path.lower()
        if any(path.startswith(prefix) for prefix in BLOCKED_PREFIXES):
            errors.append(f"{path}: generated render output must not be committed (use renders/gallery for curated images)")
            continue
        if lower.endswith(BLOCKED_SUFFIXES):
            errors.append(f"{path}: Blender scratch files must not be committed")
            continue
        if path.startswith("renders/") and lower.endswith(IMAGE_SUFFIXES):
            errors.append(f"{path}: generated renders belong in renders/out; curate into renders/gallery instead")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="Staged file paths to check")
    args = parser.parse_args(argv)
    errors = check_paths(args.paths)
    if errors:
        print("Render artifact guard failed:", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
