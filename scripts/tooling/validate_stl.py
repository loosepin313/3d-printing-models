#!/usr/bin/env python3
"""Validate STL model files without external dependencies.

Supports both binary and ASCII STL. Binary detection checks the exact
``84 + 50 * triangle_count`` file size before falling back to ASCII parsing,
so binary files whose header starts with ``solid`` are handled correctly.
"""

from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "renders", "docker"}


def _validate_binary(data: bytes) -> list[str]:
    errors: list[str] = []
    (triangle_count,) = struct.unpack_from("<I", data, 80)
    if triangle_count == 0:
        return ["binary STL declares 0 triangles"]
    stride = 50
    for index in range(triangle_count):
        offset = 84 + index * stride
        values = struct.unpack_from("<12fH", data, offset)
        if not all(math.isfinite(v) for v in values[:12]):
            errors.append(f"triangle {index} contains non-finite coordinates")
            break
    return errors


def _validate_ascii(data: bytes) -> list[str]:
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return ["ASCII STL is not valid UTF-8"]
    errors: list[str] = []
    stripped = text.lstrip()
    if not stripped.lower().startswith("solid"):
        errors.append("missing leading 'solid' header")
    if "endsolid" not in text.lower():
        errors.append("missing 'endsolid' terminator")
    facets = 0
    vertices = 0
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        token = line.split()[0].lower()
        if token == "facet":
            facets += 1
        elif token == "vertex":
            vertices += 1
            parts = line.split()
            if len(parts) != 4:
                errors.append(f"malformed vertex line: {line!r}")
                continue
            try:
                coords = [float(p) for p in parts[1:]]
            except ValueError:
                errors.append(f"non-numeric vertex: {line!r}")
                continue
            if not all(math.isfinite(c) for c in coords):
                errors.append(f"non-finite vertex: {line!r}")
    if facets == 0:
        errors.append("ASCII STL contains no facets")
    if vertices != facets * 3:
        errors.append(f"expected {facets * 3} vertices for {facets} facets, found {vertices}")
    return errors


def validate_stl_file(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"file not found: {path}"]
    data = path.read_bytes()
    size = len(data)
    if size < 84:
        return [f"file too small for STL ({size} bytes)"]
    (triangle_count,) = struct.unpack_from("<I", data, 80)
    if size == 84 + 50 * triangle_count:
        errors.extend(_validate_binary(data))
    else:
        errors.extend(_validate_ascii(data))
    return [f"{path}: {e}" for e in errors]


def discover_stl_files(root: Path = REPO_ROOT) -> list[Path]:
    found: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() != ".stl":
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts[:-1]):
            continue
        if any(part.startswith(".") for part in rel_parts):
            continue
        found.append(path)
    return found


def resolve_paths(raw_paths: list[str], root: Path = REPO_ROOT) -> list[Path]:
    if not raw_paths:
        return discover_stl_files(root)
    resolved: list[Path] = []
    for raw in raw_paths:
        candidate = Path(raw)
        if not candidate.is_absolute():
            if candidate.exists():
                candidate = candidate.resolve()
            else:
                candidate = root / candidate
        resolved.append(candidate)
    return resolved


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", help="STL files to validate (default: all model STLs in repo)")
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root for discovery")
    args = parser.parse_args(argv)
    targets = resolve_paths(args.paths, args.root)
    if not targets:
        print("No STL files found to validate.")
        return 0
    failures: list[str] = []
    for target in targets:
        failures.extend(validate_stl_file(target))
    if failures:
        print("STL validation failed:", file=sys.stderr)
        for failure in failures:
            print(f"  - {failure}", file=sys.stderr)
        return 1
    print(f"Validated {len(targets)} STL file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
