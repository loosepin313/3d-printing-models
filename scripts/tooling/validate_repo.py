#!/usr/bin/env python3
"""Repository validation used by prek hooks and CI.

Runs:
* YAML/JSON syntax checks for tracked config files
* STL structural validation for every model file
* Render config validation (``renders/config.yaml``) when present
* Scene registry sanity checks (``renders/scenes/registry.py``) when present
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.tooling import validate_stl  # noqa: E402

SKIP_PARTS = {".git", ".venv", "venv", "node_modules", "__pycache__", "renders", "docker", "tests"}
CONFIG_CANDIDATES = ("renders/config.yaml", "renders/config.yml")


def iter_config_files(root: Path) -> tuple[list[Path], list[Path]]:
    yaml_files: list[Path] = []
    json_files: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_PARTS for part in rel_parts[:-1]):
            continue
        if any(part.startswith(".") for part in rel_parts[:-1]):
            continue
        suffix = path.suffix.lower()
        if suffix in {".yml", ".yaml"}:
            yaml_files.append(path)
        elif suffix == ".json":
            json_files.append(path)
    return yaml_files, json_files


def parse_config_files(root: Path) -> list[str]:
    errors: list[str] = []
    yaml_files, json_files = iter_config_files(root)
    for path in yaml_files:
        try:
            with path.open(encoding="utf-8") as handle:
                yaml.safe_load(handle)
        except yaml.YAMLError as exc:
            errors.append(f"{path.relative_to(root)}: invalid YAML: {exc}")
        except OSError as exc:
            errors.append(f"{path.relative_to(root)}: cannot read: {exc}")
    for path in json_files:
        try:
            with path.open(encoding="utf-8") as handle:
                json.load(handle)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.relative_to(root)}: invalid JSON: {exc}")
        except OSError as exc:
            errors.append(f"{path.relative_to(root)}: cannot read: {exc}")
    return errors


def _as_paths(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, (list, tuple)):
        out: list[str] = []
        for item in value:
            if isinstance(item, str):
                out.append(item)
            elif isinstance(item, dict) and isinstance(item.get("path"), str):
                out.append(item["path"])
        return out
    return []


def _resolve_model_reference(root: Path, ref: str, model_name: str | None = None) -> Path:
    candidate = Path(ref)
    if candidate.is_absolute():
        return candidate
    direct = root / candidate
    if direct.exists():
        return direct
    # Allow configs that name a model folder or STL relative to renders/ or root.
    if model_name:
        named = root / model_name / ref
        if named.exists():
            return named
    return direct


def _model_entries(models: Any) -> list[tuple[str | None, dict[str, Any] | str]]:
    entries: list[tuple[str | None, dict[str, Any] | str]] = []
    if isinstance(models, dict):
        for name, value in models.items():
            entries.append((str(name), value))
    elif isinstance(models, list):
        for item in models:
            if isinstance(item, str):
                entries.append((None, item))
            elif isinstance(item, dict):
                name = item.get("id") or item.get("folder") or item.get("name")
                entries.append((str(name) if name else None, item))
    return entries


def validate_render_config(root: Path) -> list[str]:
    errors: list[str] = []
    config_path = next((root / rel for rel in CONFIG_CANDIDATES if (root / rel).is_file()), None)
    if config_path is None:
        return errors
    rel = config_path.relative_to(root)
    try:
        with config_path.open(encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except (yaml.YAMLError, OSError) as exc:
        return [f"{rel}: cannot parse: {exc}"]
    if not isinstance(data, dict):
        return [f"{rel}: top-level config must be a mapping"]

    if "models" not in data:
        errors.append(f"{rel}: missing 'models' section")
        return errors
    entries = _model_entries(data["models"])
    if not entries:
        errors.append(f"{rel}: 'models' is empty")
    for name, raw in entries:
        label = name or "model"
        if isinstance(raw, str):
            paths = _as_paths(raw)
        elif isinstance(raw, dict):
            paths = []
            for key in ("path", "stl", "stls", "files", "model"):
                paths.extend(_as_paths(raw.get(key)))
            if not paths:
                folder = raw.get("folder")
                if isinstance(folder, str) and folder.strip():
                    parts = raw.get("parts")
                    part_paths = []
                    if isinstance(parts, list):
                        for part in parts:
                            if isinstance(part, dict):
                                part_paths.extend(_as_paths(part.get("file") or part.get("path")))
                    paths = [str(Path(folder) / part) for part in part_paths] or [folder]
                elif name and (root / name).is_dir():
                    paths = [name]
        else:
            errors.append(f"{rel}: model {label!r} has unsupported definition")
            continue
        if not paths:
            errors.append(f"{rel}: model {label!r} does not reference any STL/path")
            continue
        for ref in paths:
            resolved = _resolve_model_reference(root, ref, name)
            if not resolved.exists():
                errors.append(f"{rel}: model {label!r} references missing path: {ref}")
            elif resolved.is_dir() and not any(resolved.glob("*.stl")):
                errors.append(f"{rel}: model {label!r} directory has no STL files: {ref}")
            elif resolved.is_file() and resolved.suffix.lower() != ".stl":
                errors.append(f"{rel}: model {label!r} reference is not an STL: {ref}")

    styles = data.get("styles")
    if styles is not None:
        if not isinstance(styles, dict) or not styles:
            errors.append(f"{rel}: 'styles' must be a non-empty mapping")
        else:
            errors.extend(_validate_style_presets(root, rel, styles))
    scenes = data.get("scenes")
    if scenes is not None and not isinstance(scenes, (dict, list)):
        errors.append(f"{rel}: 'scenes' must be a mapping or list")
    defaults = data.get("defaults")
    if defaults is not None and not isinstance(defaults, dict):
        errors.append(f"{rel}: 'defaults' must be a mapping")
    return errors


def _validate_style_presets(root: Path, rel: Path, styles: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    presets_path = root / "renders" / "materials" / "presets.py"
    if not presets_path.is_file():
        return errors
    try:
        from renders.materials.presets import PRESETS  # type: ignore[import-not-found]
    except Exception:
        return errors
    for style_name, spec in styles.items():
        if not isinstance(spec, dict):
            continue
        for key in ("preset", "material", "filament"):
            value = spec.get(key)
            if isinstance(value, str) and value not in PRESETS:
                errors.append(
                    f"{rel}: style {style_name!r} references unknown preset {value!r} (known: {', '.join(sorted(PRESETS))})"
                )
    return errors


def validate_scene_registry(root: Path) -> list[str]:
    errors: list[str] = []
    registry_path = root / "renders" / "scenes" / "registry.py"
    if not registry_path.is_file():
        return errors
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from renders.scenes import registry  # type: ignore[import-not-found]
    except Exception as exc:
        return [f"renders/scenes/registry.py: failed to import: {exc}"]
    scenes = getattr(registry, "SCENES", None)
    if not isinstance(scenes, dict) or not scenes:
        return ["renders/scenes/registry.py: SCENES is missing or empty"]
    for name, spec in scenes.items():
        module_name = getattr(spec, "module", None)
        if not module_name:
            errors.append(f"renders/scenes/registry.py: scene {name!r} has no module")
            continue
        module_path = root / (module_name.replace(".", "/") + ".py")
        if not module_path.is_file():
            errors.append(f"renders/scenes/registry.py: scene {name!r} module missing: {module_path.relative_to(root)}")
        style = getattr(spec, "style", None)
        if not style:
            errors.append(f"renders/scenes/registry.py: scene {name!r} has no style")
    return errors


def validate_stls(root: Path) -> list[str]:
    targets = validate_stl.discover_stl_files(root)
    failures: list[str] = []
    for target in targets:
        failures.extend(validate_stl.validate_stl_file(target))
    return failures


def run_validation(root: Path, *, skip_stl: bool = False, skip_configs: bool = False) -> list[str]:
    errors: list[str] = []
    if not skip_configs:
        errors.extend(parse_config_files(root))
        errors.extend(validate_render_config(root))
        errors.extend(validate_scene_registry(root))
    if not skip_stl:
        errors.extend(validate_stls(root))
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    parser.add_argument("--skip-stl", action="store_true", help="Skip STL validation")
    parser.add_argument("--skip-configs", action="store_true", help="Skip YAML/JSON/render config validation")
    parser.add_argument("--config-only", action="store_true", help="Only validate YAML/JSON and render config")
    args = parser.parse_args(argv)
    errors = run_validation(args.root, skip_stl=args.skip_stl or args.config_only, skip_configs=args.skip_configs)
    if errors:
        print(f"Repository validation failed with {len(errors)} error(s):", file=sys.stderr)
        for error in errors:
            print(f"  - {error}", file=sys.stderr)
        return 1
    print("Repository validation passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
