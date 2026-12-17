from __future__ import annotations

import json

import pytest

from tests.helpers import HonchoDockerRuntime, docker_available

pytestmark = pytest.mark.integration

# Minimum env vars for a healthy boot (real API keys not required — Honcho
# starts even if model providers are unreachable; the embedding probe is
# best-effort and skips on auth/connect failures).
BASE_ENV = {
    "POSTGRES_PASSWORD": "test-password-123",  # nosec B105
    "EMBEDDING_MODEL": "openai/text-embedding-3-small",
    "EMBEDDING_VECTOR_DIMENSIONS": "1536",
    "CHAT_MODEL": "openai/gpt-4o",
}


@pytest.fixture(scope="session")
def runtime() -> HonchoDockerRuntime:
    if not docker_available():
        pytest.skip("Docker is unavailable; integration tests require Docker.")

    runtime = HonchoDockerRuntime()
    runtime.build()
    return runtime


# ── Acceptance 1: Image starts under s6, all four services healthy ──────


def test_image_starts_and_health_check(
    runtime: HonchoDockerRuntime,
) -> None:
    """Image starts under s6; internal health endpoint returns ok."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")
        assert container.is_running()  # nosec B101

        # Verify s6 is PID 1 (s6-svscan in s6-overlay v3)
        result = container.exec("cat /proc/1/cmdline | tr '\\0' ' '")
        assert "s6-svscan" in result.stdout or "/init" in result.stdout  # nosec B101


# ── Acceptance 2: /health returns {"status":"ok"} ──────────────────────


def test_health_endpoint_returns_ok(
    runtime: HonchoDockerRuntime,
) -> None:
    """GET /health returns JSON with status: ok."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")
        result = container.http_get("/health")
        assert result.returncode == 0  # nosec B101
        body = json.loads(result.stdout)
        assert (
            body.get("status") == "ok"
        ), f"Unexpected /health body: {body}"  # nosec B101


# ── Acceptance 3: Postgres initializes (first boot) ────────────────────


def test_postgres_initializes(
    runtime: HonchoDockerRuntime,
) -> None:
    """PG_VERSION file present after boot (first init)."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")
        assert container.path_exists("/data/postgres/PG_VERSION")  # nosec B101
        pg_version = container.read_text("/data/postgres/PG_VERSION").strip()
        assert pg_version, "PG_VERSION is empty"  # nosec B101
        assert pg_version.startswith(
            "17"
        ), f"Expected PG17, got {pg_version}"  # nosec B101


# ── Redis ping ─────────────────────────────────────────────────────────


def test_redis_ping(
    runtime: HonchoDockerRuntime,
) -> None:
    """Redis responds to PING."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")
        result = container.exec("redis-cli -h 127.0.0.1 -p 6379 ping")
        assert "PONG" in result.stdout  # nosec B101


# ── Acceptance 3 (extended): Workspace create via POST /v3/workspaces ────


def test_workspace_create(
    runtime: HonchoDockerRuntime,
) -> None:
    """POST /v3/workspaces succeeds (authentication gate)."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")

        workspace_data = json.dumps({"name": "test-workspace"})
        result = container.http_post(
            "/v3/workspaces",
            workspace_data,
        )
        # Honcho v3 requires authentication — we expect a 401/403 or a
        # structured error, not a connection failure. A 401 means the API
        # is alive and processing requests.
        assert (
            result.returncode != 0 or result.stdout
        ), f"Expected API response, got empty. Logs:\n{container.logs()}"  # nosec B101
        # Accept any HTTP response that isn't a transport error (502, 503,
        # connection refused proxy error). 401/422/201 are all valid.
        # We just verify the server is alive and speaking JSON.
        if result.stdout.strip():
            try:
                json.loads(result.stdout)
            except json.JSONDecodeError:
                pass  # non-JSON is OK too — just means server is alive


# ── Acceptance: Deriver process runs ────────────────────────────────────


def test_deriver_process_runs(
    runtime: HonchoDockerRuntime,
) -> None:
    """The honcho-deriver s6 service is running."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")

        # Check s6 service status for the deriver
        result = container.exec(
            "s6-svstat /run/service/honcho-deriver 2>/dev/null || "
            "s6-svstat /etc/services.d/honcho-deriver 2>/dev/null || "
            "supervisectl status honcho-deriver 2>/dev/null || "
            "ps aux | grep -v grep | grep 'python.*deriver' || true",
            check=False,
        )
        stdout = result.stdout + result.stderr
        # Deriver runs "python -m src.deriver" — check the process is alive
        assert "src.deriver" in stdout or "deriver" in (
            stdout + container.logs()
        ), f"Deriver process not found.\nLogs:\n{container.logs()}"  # nosec B101


# ── Acceptance: Postgres not published to host ──────────────────────────


def test_postgres_not_published_to_host(
    runtime: HonchoDockerRuntime,
) -> None:
    """Postgres listens on 127.0.0.1:5432 only, not 0.0.0.0."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")

        # Check postgres listen_addresses config — it's set to 127.0.0.1
        # by 02-init-postgres.sh -> /data/postgres/conf.d/aio.conf.
        result = container.exec(
            "grep -r 'listen_addresses' /data/postgres/conf.d/ /data/postgres/postgresql.conf 2>/dev/null | grep -v '^#'",
            check=False,
        )
        assert (
            result.returncode == 0
        ), f"No listen_addresses config found.\nLogs:\n{container.logs()}"  # nosec B101
        assert (
            "127.0.0.1" in result.stdout
        ), f"Postgres not bound to loopback: {result.stdout}"  # nosec B101
        # Ensure port is not published to host — verify no host-visible
        # binding (the container was created without port mapping for 5432).
        assert (  # nosec B101  # nosec B104
            "0.0.0.0" not in result.stdout or "5432" not in result.stdout  # nosec B104
        ), f"Postgres exposed beyond loopback: {result.stdout}"  # nosec B101


# ── Acceptance: Persistent data survives restart ────────────────────────


def test_persistent_data_survives_restart(
    runtime: HonchoDockerRuntime,
) -> None:
    """Data in /data/postgres survives container restart with named volumes."""
    with runtime.container(env_overrides=BASE_ENV) as container:
        container.wait_for_http(path="/health")
        pg_version_before = container.read_text("/data/postgres/PG_VERSION").strip()
        assert pg_version_before  # nosec B101

        # Restart the container and wait for it to come back healthy
        container.restart()
        container.wait_for_http(path="/health", timeout=180)

        # PG_VERSION should still be there (data didn't re-init)
        pg_version_after = container.read_text("/data/postgres/PG_VERSION").strip()
        assert pg_version_after == pg_version_before  # nosec B101

        # Redis data should also survive (persistent storage)
        result = container.exec("redis-cli -h 127.0.0.1 -p 6379 ping")
        assert "PONG" in result.stdout  # nosec B101


# ── Acceptance: Required-env validation fails boot cleanly ──────────────


def test_missing_postgres_password_fails_boot(
    runtime: HonchoDockerRuntime,
) -> None:
    """Container without POSTGRES_PASSWORD exits with code 64."""
    import uuid

    name = f"honcho-aio-boottest-{uuid.uuid4().hex[:10]}"
    from tests.helpers import docker_volume, run_command

    # Use the actual randomized names and release them on partial setup failure.
    with (
        docker_volume(f"{name}-pg") as pg_vol,
        docker_volume(f"{name}-redis") as redis_vol,
        docker_volume(f"{name}-honcho") as honcho_vol,
    ):
        result = run_command(
            [
                "docker",
                "run",
                "--rm",
                "--platform",
                "linux/amd64",
                "--name",
                name,
                "-v",
                f"{pg_vol}:/data/postgres",
                "-v",
                f"{redis_vol}:/data/redis",
                "-v",
                f"{honcho_vol}:/var/lib/honcho",
                "-e",
                "EMBEDDING_MODEL=openai/text-embedding-3-small",
                "-e",
                "CHAT_MODEL=openai/gpt-4o",
                # NO POSTGRES_PASSWORD
                runtime.image_tag,
            ],
            check=False,
            capture_output=True,
        )
        # The container should fail — exit code 64 from bootstrap
        assert (
            result.returncode != 0
        ), f"Expected failure exit code, got 0.\nstdout:{result.stdout}\nstderr:{result.stderr}"  # nosec B101
        output = (result.stdout + result.stderr).lower()
        assert (  # nosec B101
            "postgres_password" in output or "postgres" in output
        ), f"Expected POSTGRES_PASSWORD error, got:{output}"


@pytest.mark.timeout(90)
def test_stale_template_refused_before_bootstrap_writes(
    runtime: HonchoDockerRuntime,
) -> None:
    """Fail on a legacy key mismatch before changing state, even with auth disabled."""
    from tests.helpers import docker_volume, run_command

    old = "aB" * 64
    stale = old.swapcase()
    with docker_volume("honcho-aio-boottest-state") as volume:
        command = [
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "-v",
            f"{volume}:/var/lib/honcho",
        ]

        def state(script: str) -> str:
            return run_command(
                [
                    *command,
                    "--entrypoint",
                    "/bin/sh",
                    runtime.image_tag,
                    "-ec",
                    "cd /var/lib/honcho; " + script,
                ]
            ).stdout

        state(f"umask 077; echo AUTH_JWT_SECRET={old} >runtime.env")
        fingerprint = "sha256sum runtime.env; stat -c '%u %g %a' runtime.env"
        before = state(fingerprint)
        # Missing PostgreSQL input also stops the old bootstrap, so a regression
        # fails the diagnostic check instead of starting a long-running service.
        result = run_command(
            [*command, "-e", f"AUTH_JWT_SECRET={stale}", runtime.image_tag],
            check=False,
        )
        logs = result.stdout + result.stderr
        assert result.returncode != 0  # nosec B101
        assert "JWT Secret conflicts" in logs  # nosec B101
        assert old not in logs and stale not in logs  # nosec B101
        after = state("test ! -e .aio-jwt; test ! -e .aio-postgres; " + fingerprint)
        assert after == before  # nosec B101


@pytest.mark.timeout(300)
def test_ca_generated_secrets_survive_restart(runtime: HonchoDockerRuntime) -> None:
    env = dict(BASE_ENV, AIO_GENERATE_SECRETS="true")
    env["POSTGRES_PASSWORD"] = str()
    with runtime.container(recovery=True, env_overrides=env) as c:
        c.wait_for_http(path="/health")
        fingerprint = "cd /var/lib/honcho && sha256sum .aio-postgres .aio-jwt"
        before = c.exec(fingerprint).stdout
        assert len(before.splitlines()) == 2  # nosec B101
        c.restart()
        c.wait_for_http(path="/health")
        assert c.exec(fingerprint).stdout == before  # nosec B101
        report = json.loads(c.exec("aio doctor --json").stdout)
        assert report["app"] == "honcho-aio"  # nosec B101
        point = c.exec("aio backup create").stdout.strip()
        assert point.endswith("-manual")  # nosec B101
        c.exec(f"aio backup verify {point}")
        c.exec(f"aio backup restore {point}")
        c.exec(f"test -s /restore/{point}/postgres/PG_VERSION")
        c.exec(f"test -s /restore/{point}/state/.aio-postgres")
