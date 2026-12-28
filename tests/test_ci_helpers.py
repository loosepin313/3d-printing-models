from __future__ import annotations

import os
import subprocess
from pathlib import Path

from scripts.tooling import changed_models, list_scenes, pre_push_preview


def _git(root: Path, *args: str) -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.com",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.com",
    }
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=env)


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "WallHook").mkdir()
    (root / "WallHook" / "hook.stl").write_text("stl", encoding="utf-8")
    (root / "Other").mkdir()
    (root / "Other" / "part.stl").write_text("stl", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "initial")
    return root


def test_discover_models(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    assert changed_models.discover_models(root) == ["Other", "WallHook"]


def test_changed_models_between_revisions(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    base = subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()
    (root / "WallHook" / "hook.stl").write_text("changed", encoding="utf-8")
    (root / "README.md").write_text("docs", encoding="utf-8")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "update hook")
    assert changed_models.changed_models(root, base, "HEAD") == ["WallHook"]


def test_list_scenes_fallback_and_config(tmp_path: Path) -> None:
    (tmp_path / "WallHook").mkdir()
    (tmp_path / "WallHook" / "hook.stl").write_text("stl", encoding="utf-8")
    scenes, styles, source = list_scenes.load_scenes(tmp_path)
    assert scenes and styles
    assert source == "built-in fallback"
    config = tmp_path / "renders" / "config.yaml"
    config.parent.mkdir()
    config.write_text("styles:\n  clean: {}\n  lifelike: {}\nscenes:\n  floating: {style: clean}\n", encoding="utf-8")
    scenes, styles, source = list_scenes.load_scenes(tmp_path)
    assert source == "renders/config.yaml"
    assert scenes == {"floating": "clean"}
    assert styles == ("clean", "lifelike")


def test_pre_push_preview_is_opt_in(tmp_path: Path, monkeypatch) -> None:
    root = _repo(tmp_path)
    monkeypatch.delenv("PRE_PUSH_RENDER", raising=False)
    assert pre_push_preview.main(["--root", str(root), "--dry-run"]) == 0
    monkeypatch.setenv("PRE_PUSH_RENDER", "1")
    command = pre_push_preview.render_command(
        "blender", root / "renders" / "scripts" / "render_model.py", "WallHook", "renders/out/preview"
    )
    assert command[:2] == ["blender", "--background"]
    assert "--tier" in command and "preview" in command
    # No render script yet -> gracefully skips.
    assert pre_push_preview.main(["--root", str(root)]) == 0
