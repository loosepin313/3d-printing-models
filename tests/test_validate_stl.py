from __future__ import annotations

import struct
from pathlib import Path

from scripts.tooling import validate_stl

TOP = Path(__file__).resolve().parents[1]


def make_binary_stl(header: bytes = b"binary", triangles: int = 1) -> bytes:
    header = header[:80].ljust(80, b"\0")
    body = b"".join(
        struct.pack("<12fH", 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0) for _ in range(triangles)
    )
    return header + struct.pack("<I", triangles) + body


ASCII_STL = """solid cube
  facet normal 0 0 1
    outer loop
      vertex 0 0 0
      vertex 1 0 0
      vertex 0 1 0
    endloop
  endfacet
endsolid cube
"""


def test_valid_binary_stl(tmp_path: Path) -> None:
    path = tmp_path / "ok.stl"
    path.write_bytes(make_binary_stl(b"solid binary header starts with solid"))
    assert validate_stl.validate_stl_file(path) == []


def test_valid_ascii_stl(tmp_path: Path) -> None:
    path = tmp_path / "ok.stl"
    path.write_text(ASCII_STL, encoding="utf-8")
    assert validate_stl.validate_stl_file(path) == []


def test_truncated_binary_stl_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.stl"
    data = make_binary_stl(triangles=2)
    path.write_bytes(data[:-10])
    errors = validate_stl.validate_stl_file(path)
    assert errors


def test_empty_and_garbage_rejected(tmp_path: Path) -> None:
    empty = tmp_path / "empty.stl"
    empty.write_bytes(b"")
    garbage = tmp_path / "garbage.stl"
    garbage.write_bytes(b"not an stl file at all" * 10)
    assert validate_stl.validate_stl_file(empty)
    assert validate_stl.validate_stl_file(garbage)


def test_ascii_missing_endsolid_rejected(tmp_path: Path) -> None:
    path = tmp_path / "bad.stl"
    path.write_text(ASCII_STL.replace("endsolid cube", ""), encoding="utf-8")
    assert any("endsolid" in e for e in validate_stl.validate_stl_file(path))


def test_repo_stl_files_valid() -> None:
    targets = validate_stl.discover_stl_files(TOP)
    assert targets, "expected repository STL models to be discovered"
    assert all(validate_stl.validate_stl_file(path) == [] for path in targets)
