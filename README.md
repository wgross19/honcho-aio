# honcho-aio

![Honcho](assets/app-icon.png)

Run [Honcho](https://github.com/plastic-labs/honcho) as one Unraid container. Honcho is memory for stateful agents. It stores messages, reasons in the background, then returns context, search, and peer conclusions. honcho-aio runs that stack as one image: Honcho API, PostgreSQL 17 + pgvector, Redis, and s6. Databases stay on loopback. Point Hermes at `http://<lan>:8000`. No MCP.

**Existing installation?** [Read the update and rollback guide](docs/upgrading.md) before recreating the container. Keep the database password, original signing key and all three storage mappings together. On ARM64, avoid `v3.1.0-aio.1` and `v3.3.0-aio.1` as rollback targets. Both [failed to start on native ARM64](docs/upgrading.md#choosing-a-recovery-image).

**New installation?** Use the [published Community Applications listing](https://github.com/wgross19/awesome-unraid/blob/main/honcho-aio.xml). It requires a PostgreSQL password. The [source template](honcho-aio.xml) includes options that may be absent from your installation.

## What this is for

Honcho is self-hosted agent memory. Point an AI agent harness at it and it stores, derives, and retrieves conversation context. **`honcho-aio` packages Honcho so you can run it as a hosted memory backend** for **Hermes Agent** (native `honcho_*` tools, not MCP) and any client that speaks the Honcho HTTP API. Agents connect to `http://<lan>:8000`. They never get a database URL.

## The problem it solves

Honcho will not just run. A real deployment needs four things bolted together:

1. **PostgreSQL + pgvector** — workspaces, messages, and embeddings live here
2. **Redis** — deriver queues and cache
3. **Embedding + chat models** — local Ollama or a cloud provider, with matching vector width
4. **A build** — Honcho has no official all-in-one Unraid image

Wiring those by hand on Unraid is the whole problem. `honcho-aio` does it for you.

## What you get in this container

Honcho runs under s6. Check the [published versions](https://github.com/wgross19/honcho-aio/releases) and your image digest separately from the [source pins](Dockerfile).

- **honcho-api** on `0.0.0.0:8000` (`/health` returns `{"status":"ok"}`)
- **honcho-deriver** — background derivation and dialectic
- **First-boot migrations + workspace create**
- **Provider parse** — `EMBEDDING_MODEL` and `CHAT_MODEL` use `<provider>/<model>` (split on the first `/`)
- **Dimension guard** — boot fails if the embedding width does not match `EMBEDDING_VECTOR_DIMENSIONS`

Plus the supporting infrastructure, all in the same container:

- **PostgreSQL 17 + pgvector** — loopback only, never published
- **Redis** — loopback only, never published

Pinned to official `plastic-labs/honcho` tags (`HONCHO_VERSION` + `HONCHO_GIT_SHA`). Agents connect only through HTTP on port 8000.

## Embeddings & models

Set both models as `<provider>/<model>`. Nested slashes stay in the model name (`openrouter/openai/gpt-5.4-mini`).

- **Local (recommended on Unraid)** — `EMBEDDING_MODEL=local/embeddinggemma` and a local chat model. Set `LOCAL_BASE_URL` to your OpenAI-compat endpoint (example `http://<lan>:11434/v1`). Local chat has **no cloud fallback**.
- **Cloud** — `openai/`, `openrouter/`, `together/`, `anthropic/` (chat only), or `gemini/`. Fill only the key for the provider you picked.
- **Width** — default `EMBEDDING_VECTOR_DIMENSIONS=768` for `embeddinggemma`. A mismatch fails boot.
- **Tool calling** — the chat model must support tool/function calling. Pure-chat models break deriver loops.

## First boot does the setup for you

Start empty, and the container:

1. Uses the PostgreSQL password supplied in the published template
2. Writes `/var/lib/honcho/runtime.env` (mode `600`)
3. Starts postgres, redis, honcho-api, and honcho-deriver
4. Runs migrations
5. Probes embedding width when a key/endpoint is available

No `docker exec` required.

## Install on Unraid

1. In **Apps**, choose **honcho-aio**. Map separate persistent directories to `/data/postgres`, `/data/redis` and `/var/lib/honcho`.
2. Set `POSTGRES_PASSWORD`. Keep it private and retain its original value on upgrades. The published listing requires it.
3. Set `EMBEDDING_MODEL` and `CHAT_MODEL`. Match `EMBEDDING_VECTOR_DIMENSIONS` to the embedding model. For `local/` set `LOCAL_BASE_URL`. For hosted providers supply the matching key.
4. Confirm the host port and apply. The API uses container port `8000`. Check logs for model download or DNS failures on a restricted network.
5. Wait for `http://<server>:<host-port>/health`. Connect your client, store a test message and read it back. Check the background worker separately.

## Requirements

- Unraid (with Community Applications) or any Docker host
- A LAN IP you control
- For `local/` models: an OpenAI-compat endpoint (Ollama at `http://<lan>:11434/v1` is the usual case)

## Not included

- No host PostgreSQL or Redis — both run inside the container
- No TLS / reverse proxy — Honcho listens on HTTP `:8000`
- No MCP server — Hermes uses the native Honcho memory provider
- Does not replace a live `/docker-compose/honcho` stack unless you do that yourself

## Persistence

Preserve PostgreSQL, Redis and Honcho state as one recovery set. Include hidden files, `runtime.env` and the original signing key. The [upgrade guide](docs/upgrading.md) covers backup, verification and recovery with a matching image.

## License

See the [Honcho project](https://github.com/plastic-labs/honcho) for upstream licensing terms.

## Local diagnostics

These commands require a build with `aio`. On a build without it, use Docker logs, the health endpoint and an authenticated client check.

Run these commands in an Unraid terminal. Substitute your container name if you changed it.

```bash
docker exec honcho-aio aio version
docker exec honcho-aio aio config validate
docker exec honcho-aio aio doctor
docker exec honcho-aio aio diagnostics export > honcho-aio-diagnostics.json
```

The configuration check inspects settings and mount presence. Doctor also checks local listeners. A notice is advisory. An error returns a nonzero status. Use `aio doctor --json` for scripts. A listening port does not prove an end-to-end application request, and Docker volumes can be anonymous. Verify host mappings before recreating a container.

The export includes only fixed check names, outcomes and advice. It omits log contents, credentials, host paths and user files. Review the local JSON before sharing it. The command uploads nothing.

## Internal credentials

**Supply `POSTGRES_PASSWORD` on the published CA form.** Only use generation on a fresh install where the released image and installed template both support `AIO_GENERATE_SECRETS=true`. The [source XML](honcho-aio.xml) offers this option. When enabled with an empty database and no supplied password, the container saves a generated password in `.aio-postgres` under the application home. Back up hidden files along with the database and retain your saved settings. Older templates and Compose installations can keep supplying their existing password. An explicit value takes precedence on first boot. If credentials are missing for a populated database or differ from a generated file, restore the original settings and matching backup before restarting. Never share these files.

**Upgrading with authentication?** Some 3.3.0 builds ignored the saved **JWT Secret** and generated a different key in `runtime.env`. A healthy API can still reject existing logins. [Verify the original signing key and Redis snapshot](docs/upgrading.md#before-stopping-the-old-container) before the first stop. The updated bootstrap stops on a conflict and leaves signing state intact. Check which image you are using before relying on that guard.

## Backup and recovery

First check whether your image includes `aio backup`. The settings below are in the newer source template. A published image or saved installation may lack them. Use a verified [stopped-container backup](docs/upgrading.md) if your image lacks these commands.

Save the Unraid template and any external secrets separately. In Advanced View, map a private writable host folder to `/backups`, outside every data directory. The PostgreSQL service needs traversal permission on the mount. Each recovery point is a full, unencrypted copy including sensitive state. Restrict access, monitor free space and keep independent off-host copies. Use trusted recovery points only. Checksums detect corruption but cannot authenticate the author.

Pause application writes and background jobs during the snapshot. PostgreSQL uses a verified physical backup. Other components are copied separately and can differ in time. Symlinks, special files or changing user files can prevent a backup. Check logs, resolve the cause and retry.

```bash
docker exec honcho-aio aio backup create
docker exec honcho-aio aio backup list
# Replace POINT with the identifier printed by create
docker exec honcho-aio aio backup verify POINT
```

To rehearse a restore, add a separate empty writable host folder mapped to `/restore` on an isolated recovery container. Run `docker exec RECOVERY_CONTAINER aio backup restore POINT`. This stages files under `/restore/POINT`. It never switches the live instance. Use the same image version and a fresh isolated instance with separate ports and no external clients. Map the recovered `postgres`, `redis` and `state` directories to `/data/postgres`, `/data/redis` and `/var/lib/honcho`, respectively. Verify known records, write a test record, restart and read it again. Preserve originals until the recovery has been validated. A prior image alone cannot undo a data migration.

Daily Backups defaults to off. Set `AIO_BACKUP_ENABLED=true` after a successful rehearsal. The service checks hourly after 02:00 UTC and keeps seven backup days and four ISO weeks by default. The newest point in each period counts, and periods can overlap. Manual snapshots are never rotated. Inspect `aio backup list` and the container log regularly.

<!-- fleet:upgrade -->

## Updating to v3.8.0-aio.1

Read the [cumulative upgrade notes](CHANGELOG.md) before updating. Save your Unraid template and back up persistent data. For rollback, restore the matching image and data together.

<!-- /fleet:upgrade -->
