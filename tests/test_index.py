import hashlib
import pytest

from scripts.build_index import build


def record(root):
    path = root / "formula/sample.toml"
    path.parent.mkdir()
    path.write_text('schema_version=1\nname="sample"\nversion="1.0.0"\nsha256="' + "0" * 64 + '"\n')
    return path


def test_manifest_digest_not_archive_digest(tmp_path):
    path = record(tmp_path)
    index = build(tmp_path, "test")
    assert index["entries"] == [
        {"rel_path": "formula/sample.toml", "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    ]
    assert index["revision"] == "test"


def test_invalid_digest(tmp_path):
    path = record(tmp_path)
    path.write_text(path.read_text().replace("0" * 64, "g" * 64))
    with pytest.raises(ValueError):
        build(tmp_path, "test")


def test_duplicate(tmp_path):
    path = record(tmp_path)
    path.with_name("another.toml").write_bytes(path.read_bytes())
    with pytest.raises(ValueError):
        build(tmp_path, "test")
