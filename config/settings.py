"""
Settings za Zanzibar After Dark.

Kila kitu kinachotofautiana kati ya dev na production kinasomwa kutoka
environment variables (angalia .env.example). Hakuna siri ndani ya faili hili.
"""

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name: str, default: bool = False) -> bool:
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


DEBUG = env_bool("DEBUG", False)

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured("SECRET_KEY lazima iwekwe kwenye production.")
    SECRET_KEY = "dev-only-insecure-key-do-not-use-in-production"

ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

# Render inaweka hostname ya service (xxx.onrender.com) yenyewe: iruhusiwe bila kuiandika.
RENDER_EXTERNAL_HOSTNAME = os.environ.get("RENDER_EXTERNAL_HOSTNAME", "")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
    CSRF_TRUSTED_ORIGINS.append(f"https://{RENDER_EXTERNAL_HOSTNAME}")


# --- Apps -------------------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "whitenoise.runserver_nostatic",
    "django.contrib.staticfiles",
    "django.forms",
    "storages",
    "apps.core",
    "apps.hotels",
    "apps.catalog",
    "apps.analytics",
    "apps.bookings",
    "apps.guest",
    "apps.portal",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
# Templates za widgets za forms zinaweza kubadilishwa kutoka templates/django/forms/.
FORM_RENDERER = "django.forms.renderers.TemplatesSetting"


# --- Database (Supabase Postgres) -------------------------------------------
# Dev: Postgres ya local. Production: connection string ya Supabase.
# Supabase transaction pooler (port 6543) haikubali prepared statements wala
# server-side cursors, kwa hiyo tunazizima ikiwa ndiyo inatumika.

DATABASE_URL = os.environ.get("DATABASE_URL", "")
if not DATABASE_URL:
    raise ImproperlyConfigured("DATABASE_URL lazima iwekwe (angalia .env.example).")

_db = dj_database_url.parse(DATABASE_URL, conn_max_age=600, conn_health_checks=True)
if "supabase" in (_db.get("HOST") or ""):
    _db.setdefault("OPTIONS", {})["sslmode"] = "require"
if str(_db.get("PORT")) == "6543":
    _db["CONN_MAX_AGE"] = 0
    _db["DISABLE_SERVER_SIDE_CURSORS"] = True
    _db.setdefault("OPTIONS", {})["prepare_threshold"] = None
DATABASES = {"default": _db}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Auth -------------------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


LOGIN_URL = "portal:login"
LOGIN_REDIRECT_URL = "portal:dashboard"


# --- Lugha na muda ----------------------------------------------------------

LANGUAGE_CODE = "en"
TIME_ZONE = "Africa/Dar_es_Salaam"
USE_I18N = True
# Lugha za kurasa za wageni (portal inabaki Kiingereza: hakuna LocaleMiddleware, lugha inawekwa na views za guest tu).
LANGUAGES = [
    ("en", "English"),
    ("de", "Deutsch"),
    ("it", "Italiano"),
    ("fr", "Français"),
    ("es", "Español"),
    ("ru", "Русский"),
]
LOCALE_PATHS = [BASE_DIR / "locale"]
USE_TZ = True


# --- Static (WhiteNoise) na Media (Supabase Storage) ------------------------

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]

# Supabase Storage ina API inayofanana na S3. Ikiwa vigezo vyake havijawekwa
# (mfano dev), picha zinahifadhiwa kwenye disk ya local.
SUPABASE_PROJECT_REF = os.environ.get("SUPABASE_PROJECT_REF", "")
SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "")
USE_SUPABASE_STORAGE = bool(SUPABASE_PROJECT_REF and SUPABASE_STORAGE_BUCKET)
if os.environ.get("RENDER") and not DEBUG and not USE_SUPABASE_STORAGE:
    # Disk ya Render inafutwa kila deploy: picha zingepotea bila Supabase Storage.
    raise ImproperlyConfigured("Kwenye Render, SUPABASE_PROJECT_REF na SUPABASE_STORAGE_BUCKET lazima ziwekwe.")

if USE_SUPABASE_STORAGE:
    _media_storage = {
        "BACKEND": "storages.backends.s3.S3Storage",
        "OPTIONS": {
            "bucket_name": SUPABASE_STORAGE_BUCKET,
            "endpoint_url": f"https://{SUPABASE_PROJECT_REF}.storage.supabase.co/storage/v1/s3",
            "region_name": os.environ.get("SUPABASE_STORAGE_REGION", "eu-central-1"),
            "access_key": os.environ.get("SUPABASE_S3_ACCESS_KEY_ID", ""),
            "secret_key": os.environ.get("SUPABASE_S3_SECRET_ACCESS_KEY", ""),
            "addressing_style": "path",
            "signature_version": "s3v4",
            # Bucket ni public: URL za picha zinaenda moja kwa moja kwenye CDN ya Supabase.
            "custom_domain": (
                f"{SUPABASE_PROJECT_REF}.supabase.co/storage/v1/object/public/{SUPABASE_STORAGE_BUCKET}"
            ),
            "querystring_auth": False,
            "file_overwrite": False,
            "object_parameters": {"CacheControl": "public, max-age=31536000, immutable"},
        },
    }
    MEDIA_URL = f"https://{_media_storage['OPTIONS']['custom_domain']}/"
else:
    _media_storage = {"BACKEND": "django.core.files.storage.FileSystemStorage"}
    MEDIA_URL = "/media/"
    MEDIA_ROOT = BASE_DIR / "media"
# Majaribio tu: Django itoe picha za media/ hata DEBUG ikiwa off.
SERVE_LOCAL_MEDIA = env_bool("SERVE_LOCAL_MEDIA", False)

STORAGES = {
    "default": _media_storage,
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if DEBUG
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        ),
    },
}
WHITENOISE_MAX_AGE = 31536000


# --- Usalama (production) ---------------------------------------------------

if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SECURE_REDIRECT_EXEMPT = [r"^healthz$"]  # health check ya host inaweza kuja kwa http
    SECURE_HSTS_SECONDS = int(os.environ.get("SECURE_HSTS_SECONDS", "31536000"))
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"


# Domain ya umma: QR codes zinaelekeza hapa. Lazima iwe sahihi kabla ya kuchapisha QR.
PUBLIC_BASE_URL = os.environ.get("PUBLIC_BASE_URL") or (
    f"https://{RENDER_EXTERNAL_HOSTNAME}" if RENDER_EXTERNAL_HOSTNAME else "http://localhost:8000"
)


# --- Takwimu ----------------------------------------------------------------
# Idadi ya reverse proxies (mfano nginx = 1) zinazoaminika kwa X-Forwarded-For.
NUM_PROXIES = int(os.environ.get("NUM_PROXIES", "0"))
# Header moja inayobeba IP halisi, ikiwekwa na proxy ya host (Render/Cloudflare: True-Client-IP).
# Ikiwepo inatumika kwanza; X-Forwarded-For kwenye Render inaweza kughushiwa na mgeni.
CLIENT_IP_HEADER = os.environ.get("CLIENT_IP_HEADER", "")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "zad",
        "OPTIONS": {"MAX_ENTRIES": 2000},
    }
}


# --- Logging ----------------------------------------------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
