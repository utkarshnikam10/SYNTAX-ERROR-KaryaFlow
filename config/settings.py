import os
from pathlib import Path

from psycopg.conninfo import conninfo_to_dict

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY") or (
    Path(os.environ.get("DJANGO_KEY_FILE", "/run/karya/django")).read_text().strip()
)
DEBUG = False
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]", "testserver"]
IS_CLOUD = os.environ.get("VERCEL") == "1"
if IS_CLOUD:
    for name in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL", "PUBLIC_APP_HOST"):
        host = os.environ.get(name, "").strip()
        if host and not any(char in host for char in "/:*@\\"):
            ALLOWED_HOSTS.append(host)
    CSRF_TRUSTED_ORIGINS = [
        f"https://{host}" for host in ALLOWED_HOSTS if host.endswith(".vercel.app")
    ]
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    # Vercel terminates TLS and replaces this header at its trusted edge.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "apps.operations",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
if os.environ.get("DATABASE_URL"):
    database = conninfo_to_dict(os.environ["DATABASE_URL"])
    if IS_CLOUD and database.get("sslmode", "require") not in {
        "require",
        "verify-ca",
        "verify-full",
    }:
        raise ValueError("Cloud PostgreSQL requires TLS.")
    if IS_CLOUD:
        database.setdefault("sslmode", "require")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": database.pop("dbname", ""),
            "USER": database.pop("user", ""),
            "PASSWORD": database.pop("password", ""),
            "HOST": database.pop("host", ""),
            "PORT": database.pop("port", "5432"),
            "CONN_MAX_AGE": 0,
            "DISABLE_SERVER_SIDE_CURSORS": True,
            "OPTIONS": {**database, "prepare_threshold": None},
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": "karyaflow",
            "USER": "karyaflow",
            "HOST": os.environ.get("DB_HOST", "db"),
            "PORT": os.environ.get("DB_PORT", "5432"),
            "PASSWORD": Path(os.environ.get("DB_PASSWORD_FILE", "/run/karya/postgres"))
            .read_text()
            .strip(),
        }
    }
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
            ]
        },
    }
]
USE_TZ = True
TIME_ZONE = "Asia/Kolkata"
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "static-build"
STATICFILES_DIRS = [BASE_DIR / "static"]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
DATA_UPLOAD_MAX_MEMORY_SIZE = 16_384
CSRF_FAILURE_VIEW = "config.views.csrf_failure"
