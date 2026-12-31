# Honcho AIO maintainer instructions

This repository owns the Honcho wrapper, Dockerfile, rootfs, source XML, application tests and user documentation. [Fleet](https://github.com/wgross19/aio-fleet/blob/main/fleet.yml) owns shared validation, release, upstream and distribution policy. Export [.aio-fleet.yml](.aio-fleet.yml) from Fleet when its inputs change.

## Working on the package

- Keep `HONCHO_VERSION` and `HONCHO_GIT_SHA` verified in the [Dockerfile](Dockerfile). Preserve the [Dockerfile security tests](tests/test_dockerfile_policy.py) and central security policy.
- Preserve PostgreSQL and Redis data and the Honcho state mapping together. Never rotate an existing signing key or change the embedding width to fix startup. Test old sessions and new writes through the HTTP API. Keep PostgreSQL and Redis private. Hermes uses the native Honcho interface, not MCP. The built-in API serves HTTP on port 8000.
- Consider the saved Unraid template an existing user interface. Compare old settings with the [source XML](honcho-aio.xml) and [catalog XML](https://github.com/wgross19/awesome-unraid/blob/main/honcho-aio.xml). Keep names, targets, modes, protocols and secret masking compatible.
- Update the [README](README.md) and [upgrade guide](docs/upgrading.md) together when user behavior changes. Distinguish public images from source builds. Describe any manual steps and recovery limits. Keep credentials, actual templates, data and private logs out of examples and issues.

## Before merging or publishing

Use signed commits, Conventional Commit titles and pull requests against protected `main`. Follow [the release checklist](docs/release-checklist.md), including native integration on each effective Fleet publication platform. AMD64 is current. Keep historical ARM64 recovery evidence and require separate qualification before opting back in. Check [Fleet's required producer](https://github.com/wgross19/aio-fleet/blob/main/docs/required-checks.md) on the exact PR head. A successful PR does not authorize a registry or catalog update.

Retain the original signing key, credential files, messages, uploads, vectors, Redis state and background work. Verify an existing session, a new write and model processing after replacement. Interrupt migrations and restore an independent pre-migration copy.

Keep formal changelogs release-driven. Let Fleet generate the date-first XML `<Changes>` block. Check `Project`, `Support`, `TemplateURL`, `ReadMe`, `Icon`, `Overview` and `Category` against the released package. Sync the catalog only after the [release requirements](docs/releases.md) are met.

## Code Review Rules

Report concrete regressions introduced by the diff. Point to the changed line, describe the affected scenario and explain the impact. Distinguish repository evidence from live Unraid testing.

- Flag upgrades that replace signing keys, change embedding dimensions or lose sessions, uploads or queued work. Preserve PostgreSQL, Redis and Honcho state together and recover from a consistent pre-migration copy.
- Check saved Unraid mappings against the actual HTTP listener. Flag newly reachable database or Redis endpoints and credentials or private messages exposed by logs, diagnostics or API responses.
- Trace version bumps from `HONCHO_VERSION` and `HONCHO_GIT_SHA` to the built source. Flag mismatched or unverified inputs and migration paths that can fail on existing data even when a clean installation starts.
