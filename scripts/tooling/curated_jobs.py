#!/usr/bin/env python3
"""List curated render jobs from ``renders/config.yaml``.

Prints tab-separated ``model<TAB>scene<TAB>angle<TAB>part`` rows (part may be
empty) for each model's ``curated`` entries so ``task render:gallery`` can
render exactly the marketing picks. When a model has no ``curated`` list, the
fallback picks ``studio_clean`` / ``three_quarter`` are used.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
FALLBACK_PICKS = ({"scene": "studio_clean", "angle": "three_quarter"},)


def load_models(config_path: Path) -> list[dict]:
    if not config_path.is_file():
        return []
    try:
        data = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError):
        return []
    if not isinstance(data, dict):
        return []
    models = data.get("models")
    return [m for m in models if isinstance(m, dict)] if isinstance(models, list) else []


def curated_jobs(models: list[dict], selected: set[str] | None = None) -> list[tuple[str, str, str, str]]:
    jobs: list[tuple[str, str, str, str]] = []
    seen: set[tuple[str, str, str, str]] = set()
    for model in models:
        model_id = str(model.get("id") or model.get("folder") or "").strip()
        if not model_id:
            continue
        if selected and selected != {"all"} and model_id not in selected and str(model.get("folder", "")) not in selected:
            continue
        picks = model.get("curated")
        if not isinstance(picks, list) or not picks:
            picks = list(FALLBACK_PICKS)
        for pick in picks:
            if not isinstance(pick, dict):
                continue
            scene = str(pick.get("scene") or "").strip()
            angle = str(pick.get("angle") or "").strip()
            if not scene or not angle:
                continue
            part = str(pick.get("part") or "").strip()
            job = (model_id, scene, angle, part)
            if job not in seen:
                seen.add(job)
                jobs.append(job)
    return jobs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=REPO_ROOT / "renders" / "config.yaml")
    parser.add_argument("--model", default="", help="Comma-separated model ids/folders (default: all)")
    args = parser.parse_args(argv)
    selected = {m.strip() for m in args.model.split(",") if m.strip()} or None
    for model_id, scene, angle, part in curated_jobs(load_models(args.config), selected):
        print("\t".join((model_id, scene, angle, part)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
