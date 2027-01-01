import hashlib
import json
import logging
import os
from pathlib import Path
import re
import tarfile
import tomllib

CARGO_SHA256 = "ebdf51de971758dad9515a54da04ecce611fc8a3affc85b89ed439036fe7f994"
NAME = "ripgrep"
VERSION = "14.1.1"
TARGET = "aarch64-unknown-linux-ohos"
DIGESTS = {
    "tag_object": "0e8390a66fbcf6eeac1aeb0541b367663a597c79",
    "commit": "4649aa9700619f94cf9c66876e9549d83420e16c",
    "tree": "d7a1d4d108598ad6e23d82a180c71541b221d32c",
}


def regular_file(path):
    return path.is_file() and not path.is_symlink()


def verified_metadata(cargo):
    if not regular_file(cargo):
        raise ValueError("Missing regular Cargo.toml")
    raw = cargo.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CARGO_SHA256:
        raise ValueError("Cargo.toml does not match pinned ripgrep source")
    manifest = tomllib.loads(raw.decode())
    project = manifest["package"]
    commands = [binary["name"] for binary in manifest["bin"]]
    if (
        project["name"] != NAME
        or project["version"] != VERSION
        or project["license"] != "Unlicense OR MIT"
        or commands != ["rg"]
    ):
        raise ValueError("Unexpected ripgrep package metadata")
    logging.info("Verified %s %s Cargo.toml metadata", NAME, VERSION)
    return commands[0], project["license"]


def formula_bytes(archive_digest, command, license_name):
    return (
        f'schema_version = 1\nname = "{NAME}"\nversion = "{VERSION}"\nsha256 = "{archive_digest}"\n'
        f'command = "{command}"\nlicense = "{license_name}"\n'
    ).encode()


def package(source, tap, revision):
    source = Path(source).resolve()
    tap = Path(tap).resolve()
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+", revision):
        raise ValueError("Invalid index revision")
    binary = source / "rg"
    licenses = [source / name for name in ("LICENSE-MIT", "UNLICENSE", "LICENSE")]
    if not regular_file(binary) or not os.access(binary, os.X_OK):
        raise ValueError(f"Missing executable binary: {binary}")
    if not any(regular_file(path) for path in licenses):
        raise ValueError(f"Missing redistributable license: {source}")
    provenance_path = source / "source.json"
    if not regular_file(provenance_path):
        raise ValueError(f"Missing source provenance: {provenance_path}")
    provenance = json.loads(provenance_path.read_text())
    if (
        provenance.get("repository") != "https://github.com/BurntSushi/ripgrep"
        or provenance.get("tag") != VERSION
        or any(provenance.get(key) != value for key, value in DIGESTS.items())
    ):
        raise ValueError("Source provenance does not match signed ripgrep 14.1.1")
    notices = source / "licenses/dependency-notices.txt"
    if not regular_file(notices) or not notices.read_bytes().strip():
        raise ValueError("Missing third-party dependency notices")
    command, license_name = verified_metadata(source / "Cargo.toml")
    artifact = tap / f"artifacts/{NAME}-{VERSION}-{TARGET}.tar.gz"
    manifest = tap / f"formula/{NAME}.toml"
    provenance_output = tap / f"artifacts/{NAME}-{VERSION}-{TARGET}.source.json"
    for path in (artifact, manifest, provenance_output):
        if path.exists() or path.is_symlink():
            raise FileExistsError(f"Refusing to overwrite candidate: {path}")
    if tap.exists() and (not tap.is_dir() or tap.is_symlink()):
        raise ValueError(f"Invalid Tap output directory: {tap}")
    created_files = []
    created_directories = []
    try:
        for output_directory in (artifact.parent, manifest.parent):
            missing = []
            cursor = output_directory
            while not cursor.exists():
                missing.append(cursor)
                cursor = cursor.parent
            created_directories.extend(reversed(missing))
            output_directory.mkdir(parents=True, exist_ok=True)
        files = [(binary, "bin/rg", 0o755)]
        files.extend((path, path.name, 0o644) for path in licenses if regular_file(path))
        files.append((notices, "licenses/dependency-notices.txt", 0o644))
        with tarfile.open(artifact, "x:gz", format=tarfile.USTAR_FORMAT) as bundle:
            created_files.append(artifact)
            for path, name, mode in files:
                data = path.read_bytes()
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = mode
                info.mtime = 0
                info.uid = 0
                info.gid = 0
                info.uname = ""
                info.gname = ""
                with path.open("rb") as stream:
                    bundle.addfile(info, stream)
        archive_digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
        manifest_bytes = formula_bytes(archive_digest, command, license_name)
        created_files.append(manifest)
        manifest.write_bytes(manifest_bytes)
        created_files.append(provenance_output)
        provenance_output.write_text(json.dumps(provenance, indent=4) + "\n")
    except Exception:
        for path in reversed(created_files):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError as error:
                logging.error("Unable to remove failed candidate file %s: %s", path, error)
        for path in sorted(created_directories, key=lambda item: len(item.parts), reverse=True):
            try:
                path.rmdir()
            except FileNotFoundError:
                pass
            except OSError as error:
                logging.error("Unable to remove failed candidate directory %s: %s", path, error)
        raise
    logging.info("Packaged %s %s for %s", NAME, VERSION, TARGET)
    logging.info("Archive SHA-256: %s", archive_digest)
    return {
        "archive_path": artifact,
        "manifest_path": manifest,
        "provenance_path": provenance_output,
        "archive_sha256": archive_digest,
        "manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("tap", type=Path)
    parser.add_argument("--revision", default="local")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    package(args.source, args.tap, args.revision)
