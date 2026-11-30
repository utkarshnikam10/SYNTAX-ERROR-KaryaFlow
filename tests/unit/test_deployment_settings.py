import runpy
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def test_cloud_dependency_manifest_matches_the_verified_docker_runtime():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    requirements = (ROOT / "requirements.txt").read_text().splitlines()
    assert sorted(project["dependencies"]) == sorted(filter(None, requirements))
    assert project["requires-python"] == ">=3.13"


@pytest.fixture
def deployment_env(monkeypatch, tmp_path):
    for name in (
        "VERCEL",
        "VERCEL_URL",
        "VERCEL_PROJECT_PRODUCTION_URL",
        "DJANGO_SECRET_KEY",
        "DATABASE_URL",
        "PUBLIC_APP_HOST",
    ):
        monkeypatch.delenv(name, raising=False)
    for name in ("DJANGO_KEY_FILE", "DB_PASSWORD_FILE"):
        path = tmp_path / name
        path.write_text("fixture-only-secret")
        monkeypatch.setenv(name, str(path))
    return monkeypatch


def test_compose_keeps_file_credentials_and_local_postgres(deployment_env):
    values = runpy.run_path(str(ROOT / "config/settings.py"))
    assert values["SECRET_KEY"] == "fixture-only-secret"
    assert values["DATABASES"]["default"]["HOST"] == "db"
    assert values["DATABASES"]["default"]["PASSWORD"] == "fixture-only-secret"
    assert "SECURE_SSL_REDIRECT" not in values or not values["SECURE_SSL_REDIRECT"]


def test_cloud_uses_tls_postgres_exact_hosts_and_secure_cookies(deployment_env):
    deployment_env.setenv("VERCEL", "1")
    deployment_env.setenv("VERCEL_URL", "preview-123.vercel.app")
    deployment_env.setenv("VERCEL_PROJECT_PRODUCTION_URL", "workshop.vercel.app")
    deployment_env.setenv("DJANGO_SECRET_KEY", "cloud-fixture-only")
    deployment_env.setenv("DJANGO_KEY_FILE", "/missing/key")
    deployment_env.setenv("DB_PASSWORD_FILE", "/missing/password")
    deployment_env.setenv(
        "DATABASE_URL", "postgresql://owner:p%40ss@db.example/workshop?sslmode=require"
    )
    values = runpy.run_path(str(ROOT / "config/settings.py"))
    db = values["DATABASES"]["default"]
    assert (db["NAME"], db["USER"], db["PASSWORD"]) == ("workshop", "owner", "p@ss")
    assert db["OPTIONS"]["sslmode"] == "require"
    assert db["OPTIONS"]["prepare_threshold"] is None
    assert db["CONN_MAX_AGE"] == 0 and db["DISABLE_SERVER_SIDE_CURSORS"]
    assert values["SECRET_KEY"] == "cloud-fixture-only"
    assert "preview-123.vercel.app" in values["ALLOWED_HOSTS"]
    assert "workshop.vercel.app" in values["ALLOWED_HOSTS"]
    assert "*" not in values["ALLOWED_HOSTS"]
    assert "https://workshop.vercel.app" in values["CSRF_TRUSTED_ORIGINS"]
    assert values["SESSION_COOKIE_SECURE"] and values["CSRF_COOKIE_SECURE"]
    assert values["SECURE_SSL_REDIRECT"]


@pytest.mark.parametrize("sslmode", ["disable", "allow", "prefer"])
def test_cloud_rejects_database_connections_without_required_tls(
    deployment_env, sslmode
):
    deployment_env.setenv("VERCEL", "1")
    deployment_env.setenv("DJANGO_SECRET_KEY", "cloud-fixture-only")
    deployment_env.setenv(
        "DATABASE_URL", f"postgresql://owner:fixture@db.example/db?sslmode={sslmode}"
    )
    with pytest.raises(ValueError, match="TLS"):
        runpy.run_path(str(ROOT / "config/settings.py"))
