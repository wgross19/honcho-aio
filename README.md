# honcho-aio

![Honcho](assets/app-icon.png)

Run [Honcho](https://github.com/plastic-labs/honcho) as one Unraid container. Honcho is memory for stateful agents. It stores messages, reasons in the background, then returns context, search, and peer conclusions. honcho-aio runs that stack as one image: Honcho API, PostgreSQL 17 + pgvector, Redis, and s6. Databases stay on loopback. Point Hermes at `http://<lan>:8000`. No MCP.

Install the [Unraid template](https://raw.githubusercontent.com/wgross19/awesome-unraid/main/honcho-aio.xml), set a few values, and it is ready on first boot.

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

**Honcho v3.0.12, running under s6** — the reason you are here:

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

1. Generates the internal password on a fresh CA installation or uses your supplied password
2. Writes `/var/lib/honcho/runtime.env` (mode `600`)
3. Starts postgres, redis, honcho-api, and honcho-deriver
4. Runs migrations
5. Probes embedding width when a key/endpoint is available

No `docker exec` required.

## Install (Unraid, ~3 min)

1. Install **honcho-aio** from Community Applications (or the [catalog XML](https://raw.githubusercontent.com/wgross19/awesome-unraid/main/honcho-aio.xml))
2. Keep the existing `POSTGRES_PASSWORD` on upgrades. New CA installs can leave it blank
3. Set `EMBEDDING_MODEL` and `CHAT_MODEL`. For `local/`, also set `LOCAL_BASE_URL`
4. Leave default appdata paths, Apply
5. Wait for `/health`, then point Hermes: `hermes memory setup` → `http://<lan>:8000`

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

Back up Postgres, Redis, and Honcho state under `/mnt/user/appdata/honcho-aio/` if you care about the instance.

## License

See the repo `LICENSE` if present. Honcho is under its own upstream license.

## Local diagnostics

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

The new CA template enables `AIO_GENERATE_SECRETS=true`. On an empty database the container saves a generated password in `.aio-postgres` under the application home. Back up hidden files along with the database and retain your saved settings. Older templates and Compose installations can keep supplying their existing password. An explicit value takes precedence on first boot. If credentials are missing for a populated database or differ from a generated file, restore the original settings and matching backup before restarting. Never share these files.

## Backup and recovery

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
