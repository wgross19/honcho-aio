# Honcho release checklist

Record evidence against the exact source revision, image digests and template revision. Keep private configuration and test data out of public records.

## Pull request

- [ ] Review [upstream pins](upstream-tracking.md), [manifest](../.aio-fleet.yml) and [repository controls](repo-settings.md). Verify the signed head, required check and integration results.
- [ ] Validate [source XML](../honcho-aio.xml) with Fleet. Compare its image, icon, support, project and template URLs with [the listing](https://github.com/wgross19/awesome-unraid/blob/main/honcho-aio.xml). Check the [README](../README.md), [update instructions](upgrading.md), advanced settings and test assertions against actual behavior.
- [ ] On a release PR, confirm the generated XML changes and [changelog](../CHANGELOG.md) agree. A documentation correction alone needs no version bump.

## Before changing a public tag

- [ ] Confirm the [active release route](https://github.com/wgross19/aio-fleet/blob/main/production.json) and its required evidence, custody, recovery and approvals. Stop on missing proof or a changed digest.
- [ ] Test a fresh install and upgrades with populated copies from the prior two stable images and any later shipped digest. Exercise [saved settings](https://github.com/wgross19/aio-fleet/blob/main/docs/saved-templates.md) and custom host mappings on each active publication platform (currently Linux AMD64). Record any missing platform coverage. Preserve historical ARM64 evidence and follow the recovery rows in the qualification form. Do not substitute a rebuilt image for a promoted digest.
- [ ] Retain the original signing key, credential files, messages, uploads, vectors, Redis state and background work. Verify an existing session, a new write and model processing after replacement. Interrupt migrations and restore an independent pre-migration copy.
- [ ] Exercise blank, matching and stale saved JWT settings on populated isolated copies. Confirm a stale setting stops before persistent writes and leaves secrets out of logs. Verify the original token works after resolution and recreation and that invalid tokens fail. Verify the live Redis directory and any required pre-stop export before stopping an older build.
- [ ] Recover `/data/postgres`, `/data/redis` and `/var/lib/honcho` with the previous image on separate storage. Confirm persistence after recreation. Document limitations and block unattended updates on unsupported paths.

## After approval

- [ ] Verify Docker Hub and GHCR manifests, platform digests and the release record. Confirm the user-visible pull works.
- [ ] Review the catalog PR for `honcho-aio.xml` and `icons/honcho.png`. Check the primary Community Applications feed against the merged files. Confirm a new install and a saved-template update independently.

## Qualification scope

Use the generated upgrade and recovery rows for each active CPU. Keep PostgreSQL, Redis, uploads, the original signing key and existing sessions together. Verify durable authenticated HTTP writes. Run the exceptional ARM64 recovery only when the form selects it. Follow the [Fleet procedure](https://github.com/wgross19/aio-fleet/blob/main/docs/production.md) in force. Unknown changes require full coverage. Recheck delivery after catalog lag without rebuilding the image.
