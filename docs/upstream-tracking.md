# Tracking Honcho

[The package manifest](../.aio-fleet.yml) declares a stable GitHub tag monitor for [plastic-labs/honcho](https://github.com/plastic-labs/honcho/tags). Fleet opens a pull request to change `HONCHO_VERSION` and `HONCHO_GIT_SHA` in the [Dockerfile](../Dockerfile). Resolve the selected tag to the pinned source commit. Inspect Alembic changes and provider requirements. Exercise both architectures before promotion, including the interrupted migration and independent restore paths.

Change the monitor in [Fleet](https://github.com/wgross19/aio-fleet/blob/main/fleet.yml) first and export the app manifest. Review the signed diff, release notes, architecture support and changes affecting the [saved configuration](upgrading.md). A proposed update is not a published version.

With sibling checkouts, run this from the Fleet root.

```sh
uv run aio-fleet validate-repo --repo honcho-aio --repo-path ../honcho-aio
```

Run the unit and integration suites listed in the manifest in the app checkout. Follow the [release checklist](release-checklist.md) before promotion.
