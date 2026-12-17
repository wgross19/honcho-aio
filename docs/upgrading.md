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

## Before stopping the old container

First pause clients and background writes. Check an existing authenticated session against a known message. Preserve the original template, database password and private signing material independently. Keep the working instance available until you can account for both of these risks.

- **Signing key.** On `v3.3.0-aio.1` (AMD64) and `v3.3.0-aio.2` (AMD64 and ARM64), Honcho could generate a new key on each boot even with **JWT Secret** set. The value used by clients can exist only in `/var/lib/honcho/runtime.env`. Preserve that private file **before restarting**. Keep `.aio-jwt` and `.aio-postgres` if present. Never source the file, paste a key into a terminal command or post an environment dump.
- **Redis.** Check `redis-cli CONFIG GET dir` and `redis-cli CONFIG GET dbfilename` inside the running container. On AMD64 `.1`, Redis used a different directory. Copying the mapped folder alone can lose pending work. With writers paused, export the live database using `redis-cli --rdb` to a **new private file** on persistent storage and validate it with `redis-check-rdb`. Keep an independent copy. On `.2`, verify the configured path is `/data/redis/dump.rdb`, complete a snapshot and validate it before stopping. If the process is already gone and the file is missing, locate a verified backup before proceeding.

## Make a recoverable copy

Pause clients and background work. After a clean container stop, copy the three actual host directories together into private backup storage outside them. Preserve hidden files, ownership and permissions. Verify an isolated restore with the old image before attempting a migration.

| Mount             | Preserve                                                                                                    |
| ----------------- | ----------------------------------------------------------------------------------------------------------- |
| `/data/postgres`  | PostgreSQL cluster, workspaces, messages and vectors                                                        |
| `/data/redis`     | Redis state used by background processing                                                                   |
| `/var/lib/honcho` | Honcho state, `runtime.env` and hidden credential files such as `.aio-jwt` and `.aio-postgres` when present |

Keep the exact `POSTGRES_PASSWORD`, signing material, model strings, provider settings and `EMBEDDING_VECTOR_DIMENSIONS`. Save any external credentials privately. Do not switch to generated credentials, replace a signing key or change vector width as part of an image update. If the original signing material or password is absent or conflicts with stored state, stop and recover the matching copy.

The [packaged backup and restore steps](../README.md#backup-and-recovery) apply only to images that include those commands. The public template can lack the new backup fields. A restore should use a separate instance with its own storage, ports and isolated clients.

## If JWT Secret conflicts with the previous signing key

The updated bootstrap checks the saved value against the effective key before changing persistent storage. A blank field can import a valid legacy generated key. A matching explicit value can stay in place. A different value, conflicting private files or missing evidence on an existing database requires investigation. Never delete a key file to force generation.

1. Preserve the stopped directories and untouched backup. Use new working copies for each attempt. For an exported Redis snapshot, prepare the empty Redis working directory with the verified `dump.rdb` and the image's Redis account ownership.
2. Verify privately that the old authenticated session worked with the key from the **trusted pre-upgrade copy** and that the saved override was unused. Only then clear that stale field **on the isolated copy** or supply the exact original effective value through your existing secret mechanism. Leave authentication enabled and retain the database password. An intentionally managed custom key should stay configured.
3. Test the same old token, a missing token and an invalid token on a protected record. Only the old token should succeed. Check the queue, create a new message and recreate the container. Verify both messages and the old token again. If any check fails, stop and preserve the evidence.

If an earlier attempt already overwrote `runtime.env`, matching today's setting cannot establish the old key. Recover the trusted original and reconcile subsequent writes before switching clients. A registry image backup cannot restore customer credentials or data.

## Apply an eligible update

1. Test first with an isolated copy of your data and the original settings. Use separate host paths and ports. Do not let the test instance serve real clients or write to the original shares. Avoid concurrent writers.
2. On the **Docker** tab, choose the update for **honcho-aio** only after verifying the intended image. For a specific supported tag or registry digest, edit **Repository** on the existing container and review the mappings before applying. Keep custom host ports. Do not reinstall from Apps to acquire a new field.
3. Verify the resulting image and mounts with the same commands. Check logs and the application checks below before letting clients resume. Stop if the expected data is missing, the app looks newly initialized or a credential has changed unexpectedly.

## Prove it works

Check `/health` through your normal host port, then use an existing credential and session to read an earlier message and retrieve a known file. Write a test message, confirm embedding and background processing, restart and retrieve the new message again. Keep the API on a trusted network. Do not expose PostgreSQL or Redis.

## If the upgrade fails

**Legacy rollback can require assistance.** The older images listed under **Signing key** can overwrite signing material at every start on both AMD64 and ARM64. Keep a read-only original. On an isolated recovery copy, an operator may need to stop the API and deriver, restore the matching original `runtime.env` with its original ownership and mode `0600`, and bring the services back up. Recheck the original login after every restart. AMD64 `.1` also needs a verified way to load the exported Redis data into the actual running database. Never replay a snapshot over a populated queue. Keep clients paused until the recovery has been proven.

Stop the upgraded instance and preserve its directories for diagnosis. Run the previous image by its recorded digest with the matching pre-upgrade data **restored into separate empty directories** and the original credentials and mappings. Repeat the read, write and restart checks before restoring client access. Changing an image tag cannot reverse a database migration. Never point an older database engine at the only copy of newer data.

For [support](https://github.com/wgross19/honcho-aio/issues), include the two image versions, architecture, failure stage and a short redacted error. Do not post full logs, private server addresses, template contents, keys or database files.

## What has been tested

An [ARM64 replacement test](https://github.com/wgross19/aio-fleet/actions/runs/49493769378) preserved messages and new writes. A separate [migration exercise](https://github.com/wgross19/aio-fleet/actions/runs/49684896949) interrupted six revisions between 3.7.0 and 3.8.1 on AMD64 and ARM64 and restored an independent 3.7.0 copy. It used a local test provider. Those builds do not certify an upgrade from every public 3.3.0 image. See [network and older ARM64 results](https://github.com/wgross19/awesome-unraid/blob/main/docs/image-observations.md) before selecting a recovery image.
