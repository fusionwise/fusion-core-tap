# Changelog

## Unreleased

- Require the pinned upstream `Cargo.toml` in ripgrep packaging inputs. Record verified command and license metadata in Formula v1 without adding archive members or index fields. Older Formula files remain readable.

- Add a pinned ripgrep 14.1.1 OpenHarmony packaging helper with source-provenance checks, dependency notices and non-overwriting candidate outputs. Validate all required inputs before output and clean up files and directories created by failed packaging calls.

- Establish the initial FusionBrew Core Tap project and verification workflow.

- Adopt FusionWise policy v1, local checks and the shared Ubuntu verification job.
