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


def test_guard_allows_vendored_render_assets() -> None:
    assert guard_render_artifacts.check_paths(["renders/assets/pbr/wood/albedo.jpg", "renders/assets/props/x.glb"]) == []


def test_gallery_discovers_pipeline_layout_and_index_only(tmp_path: Path) -> None:
    gallery = tmp_path / "gallery"
    primary = gallery / "wall-hook" / "clean" / "studio_clean-three_quarter.png"
    primary.parent.mkdir(parents=True)
    primary.write_bytes(b"png")
    part = gallery / "5-drive-nas-enclosure" / "Drive_Cage_-_V2" / "lifelike" / "homelab_pc-three_quarter.png"
    part.parent.mkdir(parents=True)
    part.write_bytes(b"png")
    images = build_gallery.discover_gallery(gallery)
    assert {(img.model, img.stl, img.bucket) for img in images} == {
        ("wall-hook", "", "clean"),
        ("5-drive-nas-enclosure", "Drive_Cage_-_V2", "lifelike"),
    }
    assert build_gallery.main(["--gallery-dir", str(gallery), "--index-only"]) == 0
    text = (gallery / "README.md").read_text(encoding="utf-8")
    assert "wall-hook/clean/studio_clean-three_quarter.png" in text
    assert "5-drive-nas-enclosure/Drive_Cage_-_V2/lifelike/homelab_pc-three_quarter.png" in text
