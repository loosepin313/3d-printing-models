from __future__ import annotations

import sys
from pathlib import Path

from scripts.tooling import run_stage


def test_detect_engine_reads_bpy_imports(tmp_path: Path) -> None:
    blender_script = tmp_path / "film.py"
    blender_script.write_text("import argparse\n\ndef f():\n    import bpy\n", encoding="utf-8")
    python_script = tmp_path / "generate_scene.py"
    python_script.write_text('"""Uses bpy only in prose: import bpy."""\nimport yaml\n', encoding="utf-8")
    assert run_stage.detect_engine(blender_script) == "blender"
    assert run_stage.detect_engine(python_script) == "python"
    assert run_stage.detect_engine(tmp_path / "missing.py") == "python"


def test_build_commands_match_pipeline_contract() -> None:
    assert run_stage.build_blender_command("renders/scripts/blockout.py", ["--brief", "x.yaml"]) == [
        "blender",
        "--background",
        "--factory-startup",
        "--python",
        "renders/scripts/blockout.py",
        "--",
        "--brief",
        "x.yaml",
    ]
    assert run_stage.build_container_command("renders/scripts/film.py", ["--project", "demo"]) == [
        "docker",
        "compose",
        "run",
        "--rm",
        "render",
        "blender",
        "--background",
        "--factory-startup",
        "--python",
        "renders/scripts/film.py",
        "--",
        "--project",
        "demo",
    ]
    python_command = run_stage.build_python_command("renders/scripts/validate_assets.py", ["--json"], python="py")
    assert python_command == ["py", "renders/scripts/validate_assets.py", "--json"]


def test_resolve_command_prefers_host_blender_then_container(monkeypatch) -> None:
    script = Path(__file__).resolve().parents[1] / "renders" / "scripts" / "blockout.py"
    monkeypatch.setattr(run_stage, "_which", lambda command: "/usr/bin/blender" if "blender" in command else None)
    command, mode = run_stage.resolve_command(script, ["--brief", "b.yaml"], engine="blender")
    assert mode == "blender"
    assert command[0] == "blender"

    monkeypatch.setattr(run_stage, "_which", lambda command: "/usr/bin/docker" if "docker" in command else None)
    command, mode = run_stage.resolve_command(script, ["--brief", "b.yaml"], engine="blender")
    assert mode == "container"
    assert command[:4] == ["docker", "compose", "run", "--rm"]

    monkeypatch.setattr(run_stage, "_which", lambda command: None)
    try:
        run_stage.resolve_command(script, [], engine="blender")
    except FileNotFoundError as exc:
        assert "neither Blender" in str(exc)
    else:  # pragma: no cover - defensive
        raise AssertionError("expected FileNotFoundError")


def test_resolve_command_python_engine_uses_interpreter() -> None:
    script = Path(__file__).resolve().parents[1] / "renders" / "scripts" / "generate_scene.py"
    command, mode = run_stage.resolve_command(script, ["--recommend"], engine="auto")
    assert mode == "python"
    assert command == [sys.executable, "renders/scripts/generate_scene.py", "--recommend"]


def test_main_missing_script_fails_clearly(tmp_path: Path, capsys) -> None:
    assert run_stage.main(["--script", str(tmp_path / "nope.py"), "--root", str(tmp_path)]) == 1
    assert "Stage script not found" in capsys.readouterr().err


def test_main_dry_run_prints_command_and_supports_double_dash(tmp_path: Path, capsys) -> None:
    root = tmp_path / "repo"
    script = root / "renders" / "scripts" / "blockout.py"
    script.parent.mkdir(parents=True)
    script.write_text("import bpy\n", encoding="utf-8")
    code = run_stage.main(
        ["--root", str(root), "--engine", "blender", "--blender", "blender", "--dry-run"]
        + ["--script", "renders/scripts/blockout.py", "--", "--brief", "briefs/studio_hero.yaml"]
    )
    assert code == 0
    printed = capsys.readouterr().out.strip()
    assert printed == (
        "blender --background --factory-startup --python renders/scripts/blockout.py -- --brief briefs/studio_hero.yaml"
    )
