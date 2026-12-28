#!/usr/bin/env python3
"""List available render scenes, styles and models.

Uses the pure-Python scene registry from ``renders/scenes/registry.py`` when
present, falling back to ``renders/config.yaml`` and finally built-in render
pipeline defaults so tooling works before the render pipeline lands.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
FALLBACK_STYLES = ("clean", "printer", "lifelike", "household", "outdoor")
FALLBACK_SCENES = {
    "studio_clean": "clean",
    "floating": "clean",
    "build_plate": "printer",
    "lifelike_bench": "lifelike",
    "homelab_pc": "lifelike",
}


def discover_models(root: Path) -> list[tuple[str, list[str]]]:
    skip = {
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
    models: list[tuple[str, list[str]]] = []
    for child in sorted(root.iterdir()):
        if not child.is_dir() or child.name in skip or child.name.startswith("."):
            continue
        stls = sorted(p.name for p in child.iterdir() if p.is_file() and p.suffix.lower() == ".stl")
        if stls:
            models.append((child.name, stls))
    return models


def load_scenes(root: Path) -> tuple[dict[str, str], tuple[str, ...], str]:
    registry_path = root / "renders" / "scenes" / "registry.py"
    if registry_path.is_file():
        if str(root) not in sys.path:
            sys.path.insert(0, str(root))
        try:
            from renders.scenes import registry  # type: ignore[import-not-found]
        except Exception:
            registry = None
        if registry is not None and getattr(registry, "SCENES", None):
            scenes = {name: spec.style for name, spec in registry.SCENES.items()}
            styles = tuple(getattr(registry, "STYLES", ())) or tuple(dict.fromkeys(scenes.values()))
            return scenes, styles, "renders/scenes/registry.py"
    config_path = root / "renders" / "config.yaml"
    if config_path.is_file():
        try:
            data: Any = yaml.safe_load(config_path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError):
            data = None
        if isinstance(data, dict):
            styles_data = data.get("styles")
            styles = tuple(styles_data.keys()) if isinstance(styles_data, dict) and styles_data else FALLBACK_STYLES
            scenes_data = data.get("scenes")
            scenes: dict[str, str] = {}
            if isinstance(scenes_data, dict):
                for name, spec in scenes_data.items():
                    style = spec.get("style") if isinstance(spec, dict) else None
                    scenes[str(name)] = str(style or "clean")
            elif isinstance(scenes_data, list):
                for item in scenes_data:
                    if isinstance(item, str):
                        scenes[item] = "clean"
                    elif isinstance(item, dict) and item.get("name"):
                        scenes[str(item["name"])] = str(item.get("style", "clean"))
            if scenes:
                return scenes, styles, "renders/config.yaml"
    return dict(FALLBACK_SCENES), FALLBACK_STYLES, "built-in fallback"


def format_listing(root: Path) -> str:
    scenes, styles, source = load_scenes(root)
    lines = [f"Scene source: {source}", "", "Styles:"]
    for style in styles:
        lines.append(f"  - {style}")
    lines.append("")
    lines.append("Scenes:")
    grouped: dict[str, list[str]] = {}
    for name, style in scenes.items():
        grouped.setdefault(style, []).append(name)
    for style in sorted(grouped):
        lines.append(f"  [{style}]")
        for name in sorted(grouped[style]):
            lines.append(f"    - {name}")
    lines.append("")
    lines.append("Models:")
    models = discover_models(root)
    if not models:
        lines.append("  (none found)")
    for model, stls in models:
        lines.append(f"  - {model} ({len(stls)} STL{'s' if len(stls) != 1 else ''})")
        for stl in stls:
            lines.append(f"      * {stl}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    args = parser.parse_args(argv)
    print(format_listing(args.root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
