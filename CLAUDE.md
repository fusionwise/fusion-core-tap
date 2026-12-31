# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## FusionBrew Core Tap

Keep archive digests distinct from index entry digests. Add verified CLI manifests in formula/. The OHOS build helper requires an installed NDK and an explicit Rust source checkout.

@AGENTS.md

## Verification

- Prerequisites: Python 3.11+ with venv and pip. Run `make setup` first.
- Full gate: `make check`. Isolate with `make lint`, `make build` or `make test`.
- Focused verification: `.venv/bin/python -m pytest tests/test_index.py -k digest`.
- `make dist` stages CI artifacts, not a deployment.

Use English for GitHub content and README.md; keep README_CN.md aligned. See [conventions](CONTRIBUTING.md).
