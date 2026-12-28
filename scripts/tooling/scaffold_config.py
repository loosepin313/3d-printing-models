#!/usr/bin/env python3
"""Create a minimal ``renders/config.yaml`` from models discovered in the repo.

Only used as a convenience when the render pipeline has not yet supplied a
config; it never overwrites an existing file. Matches the version 1 schema
documented by the render pipeline (list-style ``models`` with ``parts``).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from scripts.tooling.list_scenes import discover_models  # noqa: E402

FALLBACK_SCENES = ("studio_clean", "floating", "build_plate", "lifelike_bench", "homelab_pc")
FALLBACK_ANGLES = ("three_quarter", "front", "side", "top")


def build_default_config(root: Path) -> dict:
    models = []
    for folder, stls in discover_models(root):
        parts = []
        for index, stl in enumerate(stls):
            parts.append(
                {
                    "id": Path(stl).stem,
                    "file": stl,
                    "primary": index == 0,
                }
            )
        models.append(
            {
                "id": folder,
                "folder": folder,
                "material": "petg",
                "angles": list(FALLBACK_ANGLES),
                "scenes": list(FALLBACK_SCENES),
                "parts": parts,
                "curated": [
                    {"scene": "studio_clean", "angle": "three_quarter"},
                    {"scene": "floating", "angle": "three_quarter"},
                ],
            }
        )
    return {
        "version": 1,
        "repository": {
            "models_root": ".",
            "output_root": "renders/out",
            "gallery_root": "renders/gallery",
        },
        "defaults": {
            "tier": "preview",
            "material": "petg",
            "angles": list(FALLBACK_ANGLES),
        },
        "tiers": {
            "preview": {"resolution": [960, 720], "samples": 24},
            "final": {"resolution": [1920, 1440], "samples": 128},
        },
        "models": models,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="Repository root")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "renders" / "config.yaml", help="Config file to write")
    parser.add_argument("--force", action="store_true", help="Overwrite an existing config")
    args = parser.parse_args(argv)
    if args.out.exists() and not args.force:
        print(f"{args.out} already exists; not overwriting.")
        return 0
    args.out.parent.mkdir(parents=True, exist_ok=True)
    config = build_default_config(args.root)
    args.out.write_text(yaml.safe_dump(config, sort_keys=False), encoding="utf-8")
    print(f"Wrote {args.out}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
