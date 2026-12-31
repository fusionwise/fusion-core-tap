# FusionBrew Core Tap

[Chinese](README_CN.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md)

Build and verify a v1 catalog of CLI formulas. Examples are test inputs, not published bottles.

`make build` writes `dist/tap-index.json` from manifests in `formula/`. Examples under `tests/` are not releases.

## Local checks

Requires Git, Make, Python 3.11+ with venv and pip.

```sh
make setup
make check
```

Use `make lint`, `make test` or `make build` for individual stages. `make clean` removes generated output.

## Delivery

Pull requests and pushes to `main` run the checks. Tags matching `v*` repeat them and archive the build as a workflow artifact, not a public release.

License: [Apache-2.0](LICENSE).

## OHOS cross-build

Set `OHOS_NDK_HOME` to the native SDK directory, install the Rust `aarch64-unknown-linux-ohos` target and run `bash scripts/build-ohos.sh /path/to/trusted/Cargo.toml` on a pinned source tree with a lockfile. Host-only CI does not verify device compatibility.

`scripts/package_ohos.py` packages a separately prepared ripgrep 14.1.1 build input. It requires an executable `rg`, upstream license files, `licenses/dependency-notices.txt`, and a `source.json` matching the pinned upstream tag, tag object, commit and tree. Stage the unmodified root `Cargo.toml` from that same commit alongside `rg`. Before creating any output, the packager verifies its pinned SHA-256 and checks the package, version, binary name (`rg`) and license (`Unlicense OR MIT`). The two metadata fields go into the Formula, not the archive or index entry. The indexer accepts older manifests without them. It rejects malformed values and forbids C0/C1 controls and DEL in license text, including escaped characters. Existing candidate outputs are never overwritten. Revision and notice validation happens before output; failed writes remove files and directories created by that call so a corrected retry can proceed.

```sh
.venv/bin/python scripts/package_ohos.py /path/to/build-input /path/to/candidate-tap \
    --revision <tap-revision>
```

The command creates an OHOS archive, provenance and `formula/ripgrep.toml`. Generate the index with `scripts/build_index.py` in the candidate Tap. The Formula digest identifies the archive; the index entry digest identifies the raw Formula bytes. This is a reproducibility and packaging boundary, not signature verification, legal redistribution approval, or device validation.

## Engineering policy

[Organization rules for contributors and agents](AGENTS.md) · [Review process](CONTRIBUTING.md)
