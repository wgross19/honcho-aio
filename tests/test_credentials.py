import os
import re
import subprocess  # nosec B404 - execute the checked-in helper against test fixtures
from pathlib import Path

LIB = Path(__file__).resolve().parents[1] / "rootfs/usr/local/lib/aio-credentials.sh"


def secret(tmp_path, provided="", key="POSTGRES_PASSWORD"):
    (tmp_path / "cluster").mkdir(exist_ok=True)
    return subprocess.run(  # nosec B603
        [
            "/bin/bash",
            "-euc",
            '. "$1"; aio_secret "./$3" "$2" cluster runtime.env "$3"',
            "_",
            str(LIB),
            provided,
            key,
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=5,
    )


def test_generate_once_and_refuse_conflicts(tmp_path):
    item = secret(tmp_path)
    assert item.returncode == 0  # nosec B101
    assert re.fullmatch("[0-9a-f]{64}", item.stdout)  # nosec B101
    mode = (tmp_path / "POSTGRES_PASSWORD").stat().st_mode
    assert mode & 0o777 == 0o600  # nosec B101
    (tmp_path / "cluster/PG_VERSION").write_text("17")
    assert secret(tmp_path).stdout == item.stdout  # nosec B101
    conflict = secret(tmp_path, "different")
    assert (  # nosec B101
        conflict.returncode
        and "different" not in conflict.stderr
        and item.stdout not in conflict.stderr
    )
    assert secret(tmp_path).stdout == item.stdout  # nosec B101


def test_explicit_and_missing_existing_key(tmp_path):
    assert secret(tmp_path, "previous").stdout == "previous"  # nosec B101
    assert not (tmp_path / "POSTGRES_PASSWORD").exists()  # nosec B101
    (tmp_path / "cluster/PG_VERSION").write_text("17")
    assert secret(tmp_path).returncode == 64  # nosec B101
    assert secret(tmp_path, "previous").stdout == "previous"  # nosec B101


def test_truncated_and_partial_state(tmp_path):
    (tmp_path / "cluster").mkdir()
    (tmp_path / "cluster/.partial").touch()
    assert secret(tmp_path).returncode == 64  # nosec B101
    (tmp_path / "POSTGRES_PASSWORD").touch()
    assert secret(tmp_path).returncode == 64  # nosec B101


def test_recover_previous_signing_key_without_running_shell(tmp_path):
    key = "x" * 128
    (tmp_path / "runtime.env").write_text(
        "AUTH_JWT_SECRET=" + key + "\nOTHER=$(touch unsafe)\n"
    )
    assert secret(tmp_path, key="AUTH_JWT_SECRET").stdout == key  # nosec B101
    assert not (tmp_path / "unsafe").exists()  # nosec B101


JWT = "AUTH_JWT_SECRET"
ORIGINAL = "aB" * 64
STALE = ORIGINAL.swapcase()


def test_stale_template_cannot_replace_effective_key(tmp_path):
    runtime = tmp_path / "runtime.env"
    data = f"{JWT}={ORIGINAL}\n"
    runtime.write_text(data)
    result = secret(tmp_path, STALE, JWT)
    assert result.returncode == 64 and not result.stdout  # nosec B101
    assert "docs/upgrading.md" in result.stderr  # nosec B101
    assert ORIGINAL not in result.stderr and STALE not in result.stderr  # nosec B101
    assert runtime.read_text() == data  # nosec B101
    assert not (tmp_path / JWT).exists()  # nosec B101
    # After verifying the private copy, blank imports the original exactly once.
    assert secret(tmp_path, key=JWT).stdout == ORIGINAL  # nosec B101
    assert (tmp_path / JWT).read_text() == ORIGINAL + "\n"  # nosec B101
    assert (tmp_path / JWT).stat().st_mode & 0o777 == 0o600  # nosec B101
    assert secret(tmp_path, ORIGINAL, JWT).stdout == ORIGINAL  # nosec B101
    assert secret(tmp_path, STALE, JWT).returncode == 64  # nosec B101


def test_explicit_key_stays_literal_and_operator_owned(tmp_path):
    custom = "opaque=foo+bar/$(touch unsafe) (*?)\\="
    assert secret(tmp_path, custom, JWT).stdout == custom  # nosec B101
    (tmp_path / "runtime.env").write_text(f"{JWT}={custom}\n")
    assert secret(tmp_path, custom, JWT).stdout == custom  # nosec B101
    assert not (tmp_path / "unsafe").exists()  # nosec B101
    assert not (tmp_path / JWT).exists()  # nosec B101
    assert secret(tmp_path, key=JWT).returncode == 64  # nosec B101


def test_existing_database_requires_signing_evidence_even_with_override(tmp_path):
    for invalid in ("key\nMORE=x", "bad\rsplit"):
        assert secret(tmp_path, invalid, JWT).returncode == 64  # nosec B101
    (tmp_path / "cluster/PG_VERSION").write_text("17")
    assert secret(tmp_path, STALE, JWT).returncode == 64  # nosec B101
    assert secret(tmp_path, key=JWT).returncode == 64  # nosec B101
    assert not (tmp_path / JWT).exists()  # nosec B101


def test_inconsistent_or_binary_credential_files_cannot_be_bypassed(tmp_path):
    runtime = tmp_path / "runtime.env"
    saved = tmp_path / JWT
    saved.write_text(ORIGINAL + "\n")
    for malformed in (
        "",
        "OTHER=x",
        f"{JWT}=",
        f"{JWT}={STALE}\n",
        f"{JWT}={ORIGINAL}\r\n",
        f"{JWT}={ORIGINAL}\n{JWT}=",
        f"{JWT}=\n{JWT}={ORIGINAL}",
        f"{JWT}={ORIGINAL}",
        f"{JWT}={ORIGINAL}\n{JWT}={ORIGINAL}\n",
        f"{JWT}={ORIGINAL}\nexport {JWT}={STALE}\n",
        f" {JWT}={STALE}\n{JWT}={ORIGINAL}\n",
        f"{JWT} =ignored\n{JWT}={ORIGINAL}\n",
        f"{JWT}=\x00{ORIGINAL}",
        f"{JWT}={ORIGINAL}\n" + "X" * 1048576,
    ):
        runtime.write_text(malformed)
        for provided in (ORIGINAL, ""):
            result = secret(tmp_path, provided, JWT)
            assert result.returncode == 64 and not result.stdout  # nosec B101
            assert (  # nosec B101
                ORIGINAL not in result.stderr and STALE not in result.stderr
            )
        assert runtime.read_bytes() == malformed.encode()  # nosec B101
        assert saved.read_text() == ORIGINAL + "\n"  # nosec B101
    runtime.write_text(f"{JWT}={ORIGINAL}\n")
    saved.write_bytes(ORIGINAL.encode() + b"\x00\n")
    assert secret(tmp_path, ORIGINAL, JWT).returncode == 64  # nosec B101


def test_key_comparisons_ignore_shell_case_options(tmp_path):
    def reject_conflict():
        command = '. "$1"; aio_secret .aio-jwt "$2" cluster runtime.env AUTH_JWT_SECRET'
        result = subprocess.run(  # nosec B603
            ["/bin/bash", "-O", "nocasematch", "-euc", command, "_", str(LIB), STALE],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            timeout=5,
        )
        assert result.returncode == 64 and not result.stdout  # nosec B101
        assert (  # nosec B101
            ORIGINAL not in result.stderr and STALE not in result.stderr
        )

    (tmp_path / "runtime.env").write_text(f"{JWT}={ORIGINAL}\n")
    reject_conflict()
    (tmp_path / "runtime.env").unlink()
    (tmp_path / ".aio-jwt").write_text(ORIGINAL + "\n")
    reject_conflict()


def test_special_paths_refused_without_reading_fifo(tmp_path):
    for path in (tmp_path / JWT, tmp_path / "runtime.env"):
        path.symlink_to("missing")
        assert secret(tmp_path, STALE, JWT).returncode == 64  # nosec B101
        path.unlink()
        os.mkfifo(path)
        assert secret(tmp_path, STALE, JWT).returncode == 64  # nosec B101
        path.unlink()


def test_bootstrap_conflict_precedes_storage_changes(tmp_path):
    # Run the real bootstrap entry point with only disposable paths. Stop the
    # fixture at install so even a broken guard cannot start database services.
    script = LIB.parents[3] / "etc/cont-init.d/01-bootstrap.sh"
    source = script.read_text().split("install -d", 1)[0]
    source = source.replace("/usr/local/lib/aio-credentials.sh", '"$1"')
    source = source.replace("/run/honcho-aio-bootstrap-ready", "./ready")
    source = source.replace("/var/lib/honcho/", "./").replace(
        "/data/postgres", "cluster"
    )
    (tmp_path / "runtime.env").write_text(f"{JWT}={ORIGINAL}\n")
    for supplied, expected in ((STALE, 64), (ORIGINAL, 0), ("", 0)):
        result = subprocess.run(  # nosec B603
            ["/bin/bash", "-c", source, "_", str(LIB)],
            cwd=tmp_path,
            capture_output=True,
            env={"PATH": "/usr/bin:/bin", JWT: supplied},
            text=True,
            timeout=5,
        )
        assert result.returncode == expected  # nosec B101
        assert not result.stdout  # nosec B101
        assert (  # nosec B101
            ORIGINAL not in result.stderr and STALE not in result.stderr
        )
        assert list(tmp_path.iterdir()) == [tmp_path / "runtime.env"]  # nosec B101


def test_runtime_file_is_literal_data(tmp_path):
    source = (LIB.parent / "honcho-aio-lib.sh").read_text()
    script = tmp_path / "app-lib.sh"
    script.write_text(source.replace("/var/lib/honcho/runtime.env", "./runtime.env"))
    (tmp_path / "runtime.env").write_text(
        "LOCAL_API_KEY=$(touch unsafe)\nDIALECTIC_LEVELS__high__MODEL_CONFIG__model=example\n"
    )
    result = subprocess.run(  # nosec B603
        [
            "/bin/bash",
            "-euc",
            '. ./app-lib.sh; POSTGRES_PASSWORD=dummy; load_runtime; test "$DIALECTIC_LEVELS__high__MODEL_CONFIG__model" = example',
        ],
        cwd=tmp_path,
        capture_output=True,
        timeout=5,
    )
    assert result.returncode == 0  # nosec B101
    assert not (tmp_path / "unsafe").exists()  # nosec B101


def test_keep_env_services_read_retained_password(tmp_path):
    script = tmp_path / "service.sh"
    source = (LIB.parent / "honcho-aio-lib.sh").read_text()
    script.write_text(source.replace("/var/lib/honcho/", "./"))
    (tmp_path / ".aio-postgres").write_text("a" * 64 + "\n")
    command = [
        "/bin/sh",
        "-eu",
        "-c",
        '. ./service.sh; POSTGRES_PASSWORD=; load_runtime; test "${#POSTGRES_PASSWORD}" = 64',
    ]
    result = subprocess.run(  # nosec B603
        command, cwd=tmp_path, capture_output=True, timeout=5
    )
    assert result.returncode == 0  # nosec B101
    (tmp_path / ".aio-postgres").write_text("bad-data\n")
    result = subprocess.run(  # nosec B603
        command, cwd=tmp_path, capture_output=True, timeout=5
    )
    assert result.returncode != 0  # nosec B101
