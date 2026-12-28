from __future__ import annotations

from pathlib import Path

from scripts.tooling import validate_repo


def write_config(tmp_path: Path, text: str) -> Path:
    config = tmp_path / "renders" / "config.yaml"
    config.parent.mkdir(parents=True, exist_ok=True)
    config.write_text(text, encoding="utf-8")
    return config


def test_valid_config_with_model_folder(tmp_path: Path) -> None:
    model_dir = tmp_path / "WallHook"
    model_dir.mkdir()
    (model_dir / "hook.stl").write_text("placeholder", encoding="utf-8")
    write_config(
        tmp_path,
        """
models:
  WallHook:
    path: WallHook
    stl: [hook.stl]
styles:
  clean: {}
scenes:
  studio_clean: {style: clean}
""",
    )
    assert validate_repo.validate_render_config(tmp_path) == []


def test_config_missing_model_path_fails(tmp_path: Path) -> None:
    write_config(
        tmp_path,
        """
models:
  Ghost:
    path: Ghost/ghost.stl
""",
    )
    errors = validate_repo.validate_render_config(tmp_path)
    assert any("missing path" in e for e in errors)


def test_config_without_models_section_fails(tmp_path: Path) -> None:
    write_config(tmp_path, "styles:\n  clean: {}\n")
    errors = validate_repo.validate_render_config(tmp_path)
    assert any("missing 'models'" in e for e in errors)


def test_config_absent_is_ok(tmp_path: Path) -> None:
    assert validate_repo.validate_render_config(tmp_path) == []


def test_parse_invalid_yaml_and_json(tmp_path: Path) -> None:
    (tmp_path / "bad.yaml").write_text("a: [1, 2\n", encoding="utf-8")
    (tmp_path / "bad.json").write_text("{not json", encoding="utf-8")
    errors = validate_repo.parse_config_files(tmp_path)
    assert any("bad.yaml" in e for e in errors)
    assert any("bad.json" in e for e in errors)


def test_parse_skips_renders_and_dotdirs(tmp_path: Path) -> None:
    (tmp_path / "renders").mkdir()
    (tmp_path / "renders" / "generated.yaml").write_text("a: [1\n", encoding="utf-8")
    (tmp_path / ".cache").mkdir()
    (tmp_path / ".cache" / "x.yaml").write_text("a: [1\n", encoding="utf-8")
    assert validate_repo.parse_config_files(tmp_path) == []


def test_pipeline_schema_with_folder_and_parts(tmp_path: Path) -> None:
    model_dir = tmp_path / "WallHook"
    model_dir.mkdir()
    (model_dir / "WallHook-Hook.stl").write_text("placeholder", encoding="utf-8")
    write_config(
        tmp_path,
        """
models:
  - id: wall-hook
    name: "Wall Hook"
    folder: WallHook
    parts:
      - id: WallHook-Hook
        file: WallHook-Hook.stl
        primary: true
""",
    )
    assert validate_repo.validate_render_config(tmp_path) == []


def test_pipeline_schema_missing_part_file_fails(tmp_path: Path) -> None:
    model_dir = tmp_path / "WallHook"
    model_dir.mkdir()
    write_config(
        tmp_path,
        """
models:
  - id: wall-hook
    folder: WallHook
    parts:
      - id: WallHook-Hook
        file: missing.stl
        primary: true
""",
    )
    errors = validate_repo.validate_render_config(tmp_path)
    assert any("missing path" in e for e in errors)
