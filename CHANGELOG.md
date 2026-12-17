# Changelog

All notable changes to this project will be documented in this file.

## v3.8.0-aio.1 - 2026-12-17

### honcho-aio upgrade from v3.3.0-aio.2

Updates the bundled application to v3.8.0. This includes 8 upstream releases.

### Before updating

- Save your Unraid template and verify a backup of each persistent directory.
- Keep your current paths, ports and credentials. Check the service after updating.
- If recovery is needed, restore the matching data and image together. An older image cannot reverse a database migration.

### Upstream changes

- [v3.4.0](https://github.com/plastic-labs/honcho/releases/tag/v3.4.0) Verify existing credentials and API clients. Keep your saved template and compare configuration options. Test data migration and restore before upgrading. Verify your PostgreSQL backup.
- [v3.4.1](https://github.com/plastic-labs/honcho/releases/tag/v3.4.1) Check container settings and persistent storage.
- [v3.5.0](https://github.com/plastic-labs/honcho/releases/tag/v3.5.0) Keep your saved template and compare configuration options. Test data migration and restore before upgrading. Verify your PostgreSQL backup.
- [v3.6.0](https://github.com/plastic-labs/honcho/releases/tag/v3.6.0) Verify existing credentials and API clients. Check container settings and persistent storage. Test data migration and restore before upgrading. Verify your PostgreSQL backup. Check Redis persistence and recovery.
- [v3.6.1](https://github.com/plastic-labs/honcho/releases/tag/v3.6.1) Test data migration and restore before upgrading. Verify your PostgreSQL backup. Confirm every data directory maps to durable storage.
- [v3.6.2](https://github.com/plastic-labs/honcho/releases/tag/v3.6.2) Verify your PostgreSQL backup.
- [v3.7.0](https://github.com/plastic-labs/honcho/releases/tag/v3.7.0) Keep your saved template and compare configuration options. Test data migration and restore before upgrading.
- [v3.8.0](https://github.com/plastic-labs/honcho/releases/tag/v3.8.0) Keep your saved template and compare configuration options. Test data migration and restore before upgrading. Verify your PostgreSQL backup.

[Selected source](https://github.com/plastic-labs/honcho/commit/f7dafc6d500beab434723a4d322f2fe72fec0409)

## v3.3.0-aio.2 - 2026-11-04

### Documentation

- Clarify catalog setup guidance (#41)

### Fixes

- Install the s6-overlay tarball for the build arch so arm64 boots

- Persist RDB snapshots to /data/redis (#50)

## v3.3.0-aio.1 - 2026-10-08

### Maintenance

- Bump honcho to v3.1.1 (#14)

- Bump honcho to v3.3.0 (#39)

## v3.1.0-aio.1 - 2026-09-03

### Documentation

- Rewrite honcho-aio README and guides as a real app

- Apply Honcho + AIO product description

### Fixes

- Escape changelog provider/model for markdownlint

- Replace README HTML icon block with markdown image

- Replace README HTML icon block with markdown image

- Pin HONCHO_GIT_SHA to the v3.1.0 commit

- Resolve LOCAL_API_KEY for local/ chat models (GH #2)

### Maintenance

- Use official Honcho logo as app icon

- Prune stale worktrees + remove disposable venvs

- Optimize app-icon.png with oxipng

- Bump honcho to v3.1.0

## v3.0.12-aio.1 - 2026-08-23

### Other Changes

- Complete honcho-aio Dockerfile with s6-overlay, PG17+pgvector, Redis, Honcho v3.0.12 compile

- Fix s6 services + cont-init bootstrap to match spec

- Provider abstraction — `<provider>/<model>` parsing + dimension guard

- Unraid XML template (honcho-aio.xml)

- Rewrite honcho-aio.xml to Unraid CA Config attribute shape

- Track generated .aio-fleet.yml fleet contract

- Validate + pytest (10 unit, 9 integration) + trunk green

- Reconcile pgvector dims with EMBEDDING_VECTOR_DIMENSIONS at api start

- Catalog-ready XML and published fleet contract

- Set fleet upstream version_key to HONCHO_VERSION

## v0.1.3 - 2026-06-18

### Build

- Consume shared aio-base overlay

### Fixes

- Remove starter apt dependency

## v0.1.2 - 2026-05-20

### Documentation

- Document Fleetbot commit verification

## v0.1.1 - 2026-05-10

### Fixes

- Bound starter app connections
- Format starter app regression test

## v0.1.0 - 2026-05-05

### Build

- Harden apt package installs

### CI

- Gate publishes on template tests and CI
- Optimize pytest gating and Trunk uploads
- Simplify template workflow defaults
- Simplify template workflow graph
- Replace blocked sync action
- Skip unsupported dependency review
- Install template validation deps
- Capture integration diagnostics on pytest failure
- Remove automation flag and align release flow
- Standardize fleet tool configuration
- Consume shared fleet plugin config
- Pin releases to target commits
- Consolidate pytest workflow steps
- Use shared AIO workflows (#21)
- Pin shared validation policy
- Use shared AIO workflows
- Sync workflow path filters
- Sync catalog publication state
- Pin publish helper workflow fix
- Pin Docker Hub primary workflow
- Pin control-plane workflow foundation

### Dependency Updates

- Update pytest and trunk analytics uploader
- Update non-major infrastructure updates

### Documentation

- Add repository guidance
- Document central app test dependencies

### Features

- Add git-cliff release workflow
- Align fleet scaffold with current standards
- Support suite components
- Expose manual publish targets

### Fixes

- Tighten changelog spacing
- Make releases manual and gate heavy workflows
- Harden manual publish workflow
- Make derived repo validator portable
- Use workflow file selector for CI checks
- Classify local action changes
- Fail fast on init errors
- Avoid template-only integration runs
- Sync shared validation and trunk cleanup
- Sync release shim path fallback
- Prefer Docker Hub image metadata

### Maintenance

- Sync shared repository boilerplate
- Move shared automation to aio-fleet
- Declare aio-fleet ownership

### Other Changes

- Initialize reusable Unraid AIO template
- Refine public template docs and checklists
- Harden template workflows, upstream tracking, and maintenance policy
- Standardize template community defaults
- Consolidate CI workflows
- Fix awesome-unraid sync for protected main
- Simplify template sync defaults
- Merge branch 'main' into codex/template-rollup
- Merge branch 'main' into codex/fix-awesome-unraid-sync-prs
- Add Unraid support thread template
- Merge branch 'main' into codex/add-support-thread-template
- Switch template CI to pytest and integration tests
- Harden template CI, runtime, and XML tooling
- Merge branch 'main' into codex/release-target-immutability

### Refactors

- Use shared derived repo validation
- Use shared release helper shim
- Remove legacy shared contract tests

### Tests

- Use docker volumes for runtime persistence
- Cover action and container contracts
- Use shared runtime contract helpers

<!-- generated by git-cliff -->
