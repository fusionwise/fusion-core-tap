import hashlib
import json
from pathlib import Path
import tarfile
import tomllib

import pytest

from scripts import package_ohos
from scripts.build_index import build
from scripts.package_ohos import package

CARGO = (
    b'[package]\nname="ripgrep"\nversion="14.1.1"\nlicense="Unlicense OR MIT"\n[[bin]]\nname="rg"\n'
)


@pytest.fixture(autouse=True)
def pin_synthetic_cargo(monkeypatch):
    monkeypatch.setattr(
        package_ohos, "CARGO_SHA256", hashlib.sha256(CARGO).hexdigest(), raising=False
    )


@pytest.mark.parametrize("change", ["missing", "symlink", "modified"])
def test_rejects_unverified_cargo_before_output(tmp_path, change):
    root = source(tmp_path)
    cargo = root / "Cargo.toml"
    cargo.unlink()
    if change == "symlink":
        target = tmp_path / "other.toml"
        target.write_bytes(CARGO)
        cargo.symlink_to(target)
    if change == "modified":
        cargo.write_bytes(CARGO + b"\n")
    tap = tmp_path / "tap"
    with pytest.raises(ValueError, match="Cargo.toml"):
        package(root, tap, "test")
    assert not tap.exists()


@pytest.mark.parametrize(
    "old,new", [(b'"rg"', b'"bad/path"'), (b"Unlicense OR MIT", b"MIT"), (b"14.1.1", b"14.1.2")]
)
def test_rejects_wrong_pinned_metadata(tmp_path, monkeypatch, old, new):
    root = source(tmp_path)
    raw = CARGO.replace(old, new)
    (root / "Cargo.toml").write_bytes(raw)
    monkeypatch.setattr(
        package_ohos, "CARGO_SHA256", hashlib.sha256(raw).hexdigest(), raising=False
    )
    with pytest.raises(ValueError, match="metadata"):
        package(root, tmp_path / "tap", "test")
    assert not (tmp_path / "tap").exists()


def source(tmp_path, version="14.1.1", executable=b"ELF fixture"):
    root = tmp_path / "source"
    root.mkdir(parents=True)
    (root / "Cargo.toml").write_bytes(CARGO)
    (root / "rg").write_bytes(executable)
    (root / "rg").chmod(0o755)
    (root / "LICENSE-MIT").write_text("MIT license")
    (root / "UNLICENSE").write_text("public domain")
    (root / "licenses").mkdir()
    (root / "licenses/dependency-notices.txt").write_text("Third-party dependency notices\n")
    (root / "source.json").write_text(
        json.dumps(
            {
                "repository": "https://github.com/BurntSushi/ripgrep",
                "tag": "14.1.1",
                "tag_object": "0e8390a66fbcf6eeac1aeb0541b367663a597c79",
                "commit": "4649aa9700619f94cf9c66876e9549d83420e16c",
                "tree": "d7a1d4d108598ad6e23d82a180c71541b221d32c",
            }
        )
    )
    return root


def test_packages_executable_licenses_and_distinct_digests(tmp_path):
    tap = tmp_path / "tap"
    tap.mkdir()
    result = package(source(tmp_path), tap, "test-revision")
    archive = tap / "artifacts/ripgrep-14.1.1-aarch64-unknown-linux-ohos.tar.gz"
    assert result["archive_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest = (tap / "formula/ripgrep.toml").read_bytes()
    fields = tomllib.loads(manifest.decode())
    assert fields["command"] == "rg"
    assert fields["license"] == "Unlicense OR MIT"
    assert fields["sha256"] == result["archive_sha256"]
    index = build(tap, "test-revision")
    assert index["entries"][0]["sha256"] == hashlib.sha256(manifest).hexdigest()
    assert index["entries"][0]["sha256"] != result["archive_sha256"]
    with tarfile.open(archive, "r:gz") as bundle:
        assert set(bundle.getnames()) == {
            "bin/rg",
            "LICENSE-MIT",
            "UNLICENSE",
            "licenses/dependency-notices.txt",
        }
        assert (
            b"Third-party dependency notices"
            in bundle.extractfile("licenses/dependency-notices.txt").read()
        )

        assert bundle.getmember("bin/rg").mode == 0o755
        assert bundle.getmember("bin/rg").isfile()
        assert bundle.getmember("bin/rg").uname == ""
        assert bundle.extractfile("bin/rg").read() == b"ELF fixture"
    provenance = json.loads(result["provenance_path"].read_text())
    assert provenance["commit"] == "4649aa9700619f94cf9c66876e9549d83420e16c"


def test_refuses_existing_candidate_instead_of_overwriting(tmp_path):
    tap = tmp_path / "tap"
    tap.mkdir()
    archive = tap / "artifacts/ripgrep-14.1.1-aarch64-unknown-linux-ohos.tar.gz"
    archive.parent.mkdir()
    archive.write_bytes(b"existing candidate")
    with pytest.raises(FileExistsError):
        package(source(tmp_path), tap, "test-revision")
    assert archive.read_bytes() == b"existing candidate"


def test_refuses_missing_binary_and_license(tmp_path):
    root = source(tmp_path)
    (root / "rg").unlink()
    with pytest.raises(ValueError, match="binary"):
        package(root, tmp_path / "tap", "test-revision")
    root = source(tmp_path / "other")
    (root / "LICENSE-MIT").unlink()
    (root / "UNLICENSE").unlink()
    with pytest.raises(ValueError, match="license"):
        package(root, tmp_path / "tap", "test-revision")


def test_invalid_revision_leaves_no_candidate_and_can_retry(tmp_path):
    tap = tmp_path / "tap"
    tap.mkdir()
    root = source(tmp_path)
    with pytest.raises(ValueError, match="revision"):
        package(root, tap, "bad/revision")
    assert list(tap.iterdir()) == []
    result = package(root, tap, "valid-revision")
    assert result["archive_path"].is_file()
    assert result["manifest_path"].is_file()
    assert result["provenance_path"].is_file()


def test_missing_notices_has_no_output_side_effects(tmp_path):
    tap = tmp_path / "tap"
    tap.mkdir()
    root = source(tmp_path)
    (root / "licenses/dependency-notices.txt").unlink()
    with pytest.raises(ValueError, match="notices"):
        package(root, tap, "test-revision")
    assert list(tap.iterdir()) == []


def test_late_manifest_write_failure_removes_created_outputs(tmp_path, monkeypatch):
    tap = tmp_path / "tap"
    tap.mkdir()
    root = source(tmp_path)
    manifest = tap / "formula/ripgrep.toml"
    original = Path.write_bytes

    def fail_manifest(path, data):
        if path == manifest:
            raise OSError("injected manifest write failure")
        return original(path, data)

    monkeypatch.setattr(Path, "write_bytes", fail_manifest)
    with pytest.raises(OSError, match="injected"):
        package(root, tap, "test-revision")
    assert list(tap.iterdir()) == []
