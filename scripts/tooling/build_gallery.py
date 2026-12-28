#!/usr/bin/env python3
"""Build the curated ``renders/gallery`` from render outputs.

Supports the render pipeline layout::

    renders/out/<model>/<part>/<scene>/<angle>.png

(where the style bucket is looked up from the scene registry), as well as the
older bucket layout ``renders/out/<model>/<stl>/<style>-<scene>/<angle>.png``.
When ``renders/scripts/gallery.py`` exists (the render pipeline owns the final
gallery layout and ``curated`` list), ``task gallery`` delegates to it instead.

By default a curated subset of clean + lifelike/preview scenes is selected.
Falls back to every discovered render when none of the preferred buckets exist.
A README.md gallery index is generated alongside the copied images.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
EXCLUDED_DIRS = {"gallery", "build", "__pycache__"}
# Preferred style-scene buckets for curated marketing material.
DEFAULT_PREFERRED = (
    "studio_clean",
    "floating",
    "homelab_pc",
    "lifelike_bench",
    "build_plate",
    "clean-studio_clean",
    "clean-floating",
    "lifelike-homelab_pc",
    "lifelike-lifelike_bench",
    "printer-build_plate",
)


def scene_style_map(root: Path) -> dict[str, str]:
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    try:
        from renders.scenes import registry  # type: ignore[import-not-found]
    except Exception:
        return {}
    scenes = getattr(registry, "SCENES", {})
    return {name: spec.style for name, spec in scenes.items()}


@dataclass(frozen=True)
class RenderImage:
    source: Path
    model: str
    stl: str
    bucket: str
    angle: str

    @property
    def relative(self) -> Path:
        return Path(self.model) / self.stl / self.bucket / self.source.name


def discover_renders(renders_dir: Path) -> list[RenderImage]:
    images: list[RenderImage] = []
    if not renders_dir.is_dir():
        return images
    for path in sorted(renders_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        rel_parts = path.relative_to(renders_dir).parts
        if any(part in EXCLUDED_DIRS for part in rel_parts[:-1]):
            continue
        # Accept renders/<model>/... when scanning renders/ directly, or
        # renders/out/<model>/... when scanning renders/out/.
        parts = rel_parts[1:] if rel_parts[0] == "out" else rel_parts
        if len(parts) < 4:
            continue
        model, stl, bucket, filename = parts[-4], parts[-3], parts[-2], parts[-1]
        images.append(RenderImage(path, model, stl, bucket, Path(filename).stem))
    return images


def normalize_pipeline_layout(images: list[RenderImage], renders_dir: Path, repo_root: Path) -> list[RenderImage]:
    """Map pipeline ``<scene>`` buckets to the ``<style>-<scene>`` bucket naming."""
    styles = scene_style_map(repo_root)
    if not styles:
        return images
    normalized: list[RenderImage] = []
    for img in images:
        scene = img.bucket
        style = styles.get(scene)
        if style and "-" not in scene:
            bucket = f"{style}-{scene}"
            rel_source = img.source
            rel_parts = rel_source.relative_to(renders_dir).parts
            if rel_parts and rel_parts[0] == "out":
                rel_parts = rel_parts[1:]
            model, stl, _, filename = rel_parts[-4], rel_parts[-3], rel_parts[-2], rel_parts[-1]
            relative = Path(model) / stl / bucket / filename
            normalized.append(RenderImage(rel_source, img.model, img.stl, bucket, img.angle))
            # keep the custom relative path for copying
            normalized[-1] = RenderImage.__new__(RenderImage)
            object.__setattr__(normalized[-1], "source", rel_source)
            object.__setattr__(normalized[-1], "model", img.model)
            object.__setattr__(normalized[-1], "stl", img.stl)
            object.__setattr__(normalized[-1], "bucket", bucket)
            object.__setattr__(normalized[-1], "angle", img.angle)
            object.__setattr__(normalized[-1], "_relative", relative)
        else:
            normalized.append(img)
    return normalized


def select_renders(images: list[RenderImage], preferred: tuple[str, ...] = DEFAULT_PREFERRED) -> list[RenderImage]:
    if not preferred:
        return images
    preferred_set = set(preferred)
    selected = [img for img in images if img.bucket in preferred_set]
    return selected or images


def discover_gallery(gallery_dir: Path) -> list[RenderImage]:
    """Discover the images already curated into ``renders/gallery``."""
    images: list[RenderImage] = []
    if not gallery_dir.is_dir():
        return images
    for path in sorted(gallery_dir.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in IMAGE_SUFFIXES:
            continue
        rel_parts = path.relative_to(gallery_dir).parts
        # The render pipeline writes primary renders as <model>/<style>/<file>
        # and non-primary parts as <model>/<part>/<style>/<file>; the legacy
        # layout always had four parts (<model>/<stl>/<bucket>/<file>).
        if len(rel_parts) >= 4:
            model, stl, bucket, filename = rel_parts[-4:]
        elif len(rel_parts) == 3:
            model, bucket, filename = rel_parts
            stl = ""
        else:
            continue
        images.append(RenderImage(path, model, stl, bucket, Path(filename).stem))
    return images


def build_gallery(
    renders_dir: Path,
    gallery_dir: Path,
    *,
    preferred: tuple[str, ...] = DEFAULT_PREFERRED,
    include_all: bool = False,
    clean: bool = False,
) -> tuple[list[RenderImage], Path]:
    images = discover_renders(renders_dir)
    selected = images if include_all else select_renders(images, preferred)
    gallery_dir.mkdir(parents=True, exist_ok=True)
    if clean:
        for child in gallery_dir.iterdir():
            if child.is_dir():
                shutil.rmtree(child)
            elif child.name != ".gitkeep":
                child.unlink()
    for image in selected:
        destination = gallery_dir / image.relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(image.source, destination)
    # Index everything currently in the gallery so incremental refreshes (CI
    # rendering only changed models) keep entries for untouched models.
    final_images = discover_gallery(gallery_dir)
    readme = gallery_dir / "README.md"
    readme.write_text(render_gallery_readme(final_images), encoding="utf-8")
    return final_images, readme


def render_gallery_readme(images: list[RenderImage]) -> str:
    lines = [
        "# Render gallery",
        "",
        "Curated, committed renders generated by the Blender pipeline.",
        "Regenerate with `task gallery` after producing renders under `renders/out/`.",
        "",
    ]
    if not images:
        lines.extend(["No renders available yet.", ""])
        return "\n".join(lines)
    grouped: dict[str, list[RenderImage]] = {}
    for image in images:
        grouped.setdefault(image.model, []).append(image)
    for model in sorted(grouped):
        lines.append(f"## {model}")
        lines.append("")
        for image in sorted(grouped[model], key=lambda img: (img.stl, img.bucket, img.angle)):
            part = image.stl or "primary"
            alt = f"{image.model} {part} {image.bucket} {image.angle}"
            rel = image.relative.as_posix()
            lines.append(f"### {part} - {image.bucket} - {image.angle}")
            lines.append("")
            lines.append(f"![{alt}]({rel})")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--renders-dir", type=Path, default=REPO_ROOT / "renders", help="Renders output directory")
    parser.add_argument("--gallery-dir", type=Path, default=REPO_ROOT / "renders" / "gallery", help="Curated gallery dir")
    parser.add_argument("--preferred", action="append", default=None, help="Preferred style-scene bucket (repeatable)")
    parser.add_argument("--all", action="store_true", help="Include every discovered render instead of curated subset")
    parser.add_argument("--clean", action="store_true", help="Remove existing gallery contents before copying")
    parser.add_argument("--index-only", action="store_true", help="Only regenerate the gallery README from existing files")
    args = parser.parse_args(argv)
    if args.index_only:
        images = discover_gallery(args.gallery_dir)
        args.gallery_dir.mkdir(parents=True, exist_ok=True)
        readme = args.gallery_dir / "README.md"
        readme.write_text(render_gallery_readme(images), encoding="utf-8")
        print(f"Indexed {len(images)} gallery render(s) and wrote {readme}.")
        return 0
    preferred = tuple(args.preferred) if args.preferred else DEFAULT_PREFERRED
    images, readme = build_gallery(
        args.renders_dir,
        args.gallery_dir,
        preferred=preferred,
        include_all=args.all,
        clean=args.clean,
    )
    if not images:
        print(f"No renders found under {args.renders_dir}; gallery index written to {readme}.", file=sys.stderr)
        return 0
    print(f"Copied {len(images)} render(s) into {args.gallery_dir} and wrote {readme}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
