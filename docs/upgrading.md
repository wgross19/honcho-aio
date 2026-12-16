# Updating Honcho on Unraid

**Keep the original signing key and all three storage mounts.** A working health endpoint can coexist with broken authentication, missing messages or a stalled background worker.

## Before changing the container

1. Review [the published releases](https://github.com/wgross19/honcho-aio/releases) and the [catalog template](https://github.com/wgross19/awesome-unraid/blob/main/honcho-aio.xml). Check your starting version, platform, intended destination and any required intermediate step. A change on `main`, a new XML file or a successful build alone cannot establish that this upgrade is supported. If your path is unclear, keep the working image.
2. Save your Unraid template privately, including the selected repository, port mappings, paths and credentials. Record the running image and its repository digests. A rolling `latest` can move independently of the last formal release. Use your container name if you renamed it.

```bash
name=honcho-aio
docker inspect --format '{{.Config.Image}} {{.Image}}' "$name"
docker image inspect --format '{{.Os}}/{{.Architecture}} {{json .RepoDigests}}' "$(docker inspect --format '{{.Image}}' "$name")"
docker inspect --format '{{range .Mounts}}{{println .Destination .Type .Source .RW}}{{end}}' "$name"
docker port "$name"
```

Keep these results private. If there is no repository digest, preserve a usable local image copy before updating. Keep your existing backup and old image until you have tested the upgraded installation. See [Unraid's container settings](https://docs.unraid.net/unraid-os/using-unraid-to/run-docker-containers/managing-and-customizing-containers/) and [saved template recovery](https://docs.unraid.net/unraid-os/troubleshooting/common-issues/docker-troubleshooting/).

## Choosing a recovery image

Match the recorded digest and platform to a version you have successfully used with that data. A multi-platform tag can include a broken startup binary on one CPU.

- **ARM64** — `v3.1.0-aio.1` and `v3.3.0-aio.1` both failed with `exec format error` on [a native ARM64 runner](https://github.com/wgross19/aio-fleet/actions/runs/49746559490/job/153247507145). Avoid both for recovery. The working `v3.3.0-aio.2` image created the test messages before each failed start. The replacement recovered those messages and retained new writes after recreation. This does not prove either failed image could create a working installation.
- **AMD64** — [All three releases started](https://github.com/wgross19/aio-fleet/actions/runs/49746559490/job/153247506708) and created their own messages. The replacement read those messages, wrote new ones and retained both after recreation.

These tests used [a specific wrapper revision](https://github.com/wgross19/honcho-aio/commit/d9cdc943979421567f317d0c284e985e2763e4d4) with disposable data. If you see a startup error, preserve the original directories. Identify the last image that actually wrote your data and restore its matching copy in isolation. Do not reinitialize the database to fix an executable-format error.

## Make a recoverable copy

Pause clients and background work. After a clean container stop, copy the three actual host directories together into private backup storage outside them. Preserve hidden files, ownership and permissions. Verify an isolated restore with the old image before attempting a migration.

| Mount             | Preserve                                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------------------- |
| `/data/postgres`  | PostgreSQL cluster, workspaces, messages and vectors                                                        |
| `/data/redis`     | Redis state used by background processing                                                                   |
| `/var/lib/honcho` | Honcho state, `runtime.env` and hidden credential files such as `.aio-jwt` and `.aio-postgres` when present |

Keep the exact `POSTGRES_PASSWORD`, signing material, model strings, provider settings and `EMBEDDING_VECTOR_DIMENSIONS`. Save any external credentials privately. Do not switch to generated credentials, replace a signing key or change vector width as part of an image update. If the original signing material or password is absent or conflicts with stored state, stop and recover the matching copy.

The [packaged backup and restore steps](../README.md#backup-and-recovery) apply only to images that include those commands. The public template can lack the new backup fields. A restore should use a separate instance with its own storage, ports and isolated clients.

## Apply an eligible update

1. Test first with an isolated copy of your data and the original settings. Use separate host paths and ports. Do not let the test instance serve real clients or write to the original shares. Avoid concurrent writers.
2. On the **Docker** tab, choose the update for **honcho-aio** only after verifying the intended image. For a specific supported tag or registry digest, edit **Repository** on the existing container and review the mappings before applying. Keep custom host ports. Do not reinstall from Apps to acquire a new field.
3. Verify the resulting image and mounts with the same commands. Check logs and the application checks below before letting clients resume. Stop if the expected data is missing, the app looks newly initialized or a credential has changed unexpectedly.

## Prove it works

Check `/health` through your normal host port, then use an existing credential and session to read an earlier message and retrieve a known file. Write a test message, confirm embedding and background processing, restart and retrieve the new message again. Keep the API on a trusted network. Do not expose PostgreSQL or Redis.

## If the upgrade fails

Stop the upgraded instance and preserve its directories for diagnosis. Run the previous image by its recorded digest with the matching pre-upgrade data **restored into separate empty directories** and the original credentials and mappings. Repeat the read, write and restart checks before restoring client access. Changing an image tag cannot reverse a database migration. Never point an older database engine at the only copy of newer data.

For [support](https://github.com/wgross19/honcho-aio/issues), include the two image versions, architecture, failure stage and a short redacted error. Do not post full logs, private server addresses, template contents, keys or database files.

## What has been tested

An [ARM64 replacement test](https://github.com/wgross19/aio-fleet/actions/runs/49493769378) preserved messages and new writes. A separate [migration exercise](https://github.com/wgross19/aio-fleet/actions/runs/49684896949) interrupted six revisions between 3.7.0 and 3.8.1 on AMD64 and ARM64 and restored an independent 3.7.0 copy. It used a local test provider. Those builds do not certify an upgrade from every public 3.3.0 image. See [network and older ARM64 results](https://github.com/wgross19/awesome-unraid/blob/main/docs/image-observations.md) before selecting a recovery image.
