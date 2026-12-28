from __future__ import annotations

from pathlib import Path

from scripts.tooling import build_gallery, guard_render_artifacts


def test_guard_allows_gallery_and_source() -> None:
    assert (
        guard_render_artifacts.check_paths(
            ["renders/gallery/WallHook/hook/clean/floating/hero.png", "renders/scripts/render_model.py", "README.md"]
        )
        == []
    )


def test_guard_blocks_generated_outputs() -> None:
    errors = guard_render_artifacts.check_paths(
        ["renders/out/WallHook/hero.png", "renders/WallHook.png", "renders/scene.blend1"]
    )
    assert len(errors) == 3


def make_render(root: Path, model: str, stl: str, bucket: str, angle: str) -> Path:
    path = root / "out" / model / stl / bucket / f"{angle}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"png")
    return path


def test_gallery_prefers_curated_buckets(tmp_path: Path) -> None:
    renders = tmp_path / "renders"
    make_render(renders, "WallHook", "hook", "clean-studio_clean", "hero")
    make_render(renders, "WallHook", "hook", "clean-floating", "front")
    make_render(renders, "WallHook", "hook", "outdoor_beach-beach", "hero")
    gallery = tmp_path / "gallery"
    images, readme = build_gallery.build_gallery(renders, gallery)
    buckets = {img.bucket for img in images}
    assert buckets == {"clean-studio_clean", "clean-floating"}
    assert (gallery / "WallHook/hook/clean-floating/front.png").is_file()
    assert not (gallery / "WallHook/hook/outdoor_beach-beach").exists()
    text = readme.read_text(encoding="utf-8")
    assert "clean-floating" in text
    assert "![WallHook hook clean-floating front]" in text


def test_gallery_falls_back_and_handles_empty(tmp_path: Path) -> None:
    renders = tmp_path / "renders"
    make_render(renders, "WallHook", "hook", "printer-interior", "side")
    gallery = tmp_path / "gallery"
    images, _ = build_gallery.build_gallery(renders, gallery)
    assert [img.bucket for img in images] == ["printer-interior"]

    empty_gallery = tmp_path / "empty"
    images, readme = build_gallery.build_gallery(tmp_path / "missing", empty_gallery)
    assert images == []
    assert "No renders available yet" in readme.read_text(encoding="utf-8")
