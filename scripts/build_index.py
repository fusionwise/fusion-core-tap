import hashlib
import json
import logging
from pathlib import Path
import re
import shutil
import subprocess
import tomllib


def build(root, revision):
    entries = []
    names = set()
    for kind in ["formula"]:
        folder = root / kind
        for path in sorted(folder.rglob("*.toml")):
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError(f"Invalid path: {path}")
            raw = path.read_bytes()
            data = tomllib.loads(raw.decode())
            name = data.get("name", "")
            if type(data.get("schema_version")) is not int or data["schema_version"] != 1:
                raise ValueError(f"Invalid schema: {path}")
            if not re.fullmatch(r"[a-z0-9][a-z0-9.+-]*", name) or (kind, name) in names:
                raise ValueError(f"Invalid or duplicate name: {path}")
            names.add((kind, name))
            if not re.fullmatch(r"[0-9a-f]{64}", data.get("sha256", "")) or not re.fullmatch(
                r"[0-9]+[.][0-9]+[.][0-9]+", data.get("version", "")
            ):
                raise ValueError(f"Invalid archive digest or version: {path}")
            for field, pattern in (
                ("command", r"[a-zA-Z0-9][a-zA-Z0-9._+-]{0,127}"),
                ("license", r"(?!.*[\x00-\x1f\x7f-\x9f\u2028\u2029])\S(?:.{0,254}\S)?"),
            ):
                if field in data and (
                    not isinstance(data[field], str) or not re.fullmatch(pattern, data[field])
                ):
                    raise ValueError(f"Invalid {field} metadata: {path}")
            rel = path.relative_to(root).as_posix()
            entries.append({"rel_path": rel, "sha256": hashlib.sha256(raw).hexdigest()})
    return {"schema_version": 1, "tap_name": "core", "revision": revision, "entries": entries}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"], capture_output=True, text=True
    )
    index = build(Path.cwd(), head.stdout.strip() or "local")
    out = Path("dist")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir()
    for entry in index["entries"]:
        path = Path(entry["rel_path"])
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, out / path)
    (out / "tap-index.json").write_text(json.dumps(index, indent=4) + "\n")
    logging.info("Indexed %d manifests", len(index["entries"]))
