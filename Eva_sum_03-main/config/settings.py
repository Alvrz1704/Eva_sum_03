"""Configuración de Juego Manía para desarrollo y producción."""

import os
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

from django.core.exceptions import ImproperlyConfigured
from dotenv import dotenv_values

BASE_DIR = Path(__file__).resolve().parent.parent
local_env = dotenv_values(BASE_DIR / ".env", interpolate=False, encoding="utf-8-sig")


def env(name, default=""):
    value = os.environ.get(name, local_env.get(name))
    return default if value is None else value.strip()


def env_list(name, default=""):
    return [item.strip() for item in env(name, default).split(",") if item.strip()]


def origen_https_valido(valor):
    try:
        origen = urlsplit(valor)
        return (
            origen.scheme == "https" and bool(origen.hostname)
            and not (origen.path or origen.query or origen.fragment or origen.username)
            and "@" not in valor and "*" not in valor and not any(c.isspace() for c in valor)
            and origen.port != 0
        )
    except ValueError:
        return False


def debug_enabled():
    # Algunas herramientas usan DEBUG para indicar nombres de módulos.
    for value in (os.getenv("DEBUG"), local_env.get("DEBUG")):
        flag = (value or "").strip().lower()
        if flag in ("true", "false", "1", "0"):
            return flag in ("true", "1")
    return False


SECRET_KEY = env("SECRET_KEY")
if not SECRET_KEY:
    raise ImproperlyConfigured("Define una SECRET_KEY privada para este entorno.")

DEBUG = debug_enabled()
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]" if DEBUG else "")
if not ALLOWED_HOSTS or any("*" in host for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("ALLOWED_HOSTS debe indicar los hosts permitidos sin asteriscos.")

CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")

if not DEBUG:
    if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-"):
        raise ImproperlyConfigured("Genera una SECRET_KEY aleatoria de al menos 50 caracteres.")
    if not all(origen_https_valido(origen) for origen in CSRF_TRUSTED_ORIGINS):
        raise ImproperlyConfigured("CSRF_TRUSTED_ORIGINS requiere orígenes HTTPS sin rutas ni comodines.")
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # El dominio y todos sus subdominios deben admitir HTTPS antes de optar por preload.
    SECURE_HSTS_INCLUDE_SUBDOMAINS = env("SECURE_HSTS_INCLUDE_SUBDOMAINS").lower() == "true"
    SECURE_HSTS_PRELOAD = env("SECURE_HSTS_PRELOAD").lower() == "true"
    if SECURE_HSTS_PRELOAD and not SECURE_HSTS_INCLUDE_SUBDOMAINS:
        raise ImproperlyConfigured("HSTS preload requiere incluir los subdominios.")
    SECURE_HSTS_SECONDS = 31_536_000 if SECURE_HSTS_PRELOAD else 3600

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'Juegomania',
]

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework_simplejwt.authentication.JWTAuthentication"],
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=30),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=1),
}

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'


archivo_sqlite = env("SQLITE_PATH") or ("desarrollo.sqlite3" if DEBUG else "produccion.sqlite3")
ruta_sqlite = (BASE_DIR / archivo_sqlite).resolve()
if not DEBUG and ruta_sqlite in {
    (BASE_DIR / nombre).resolve() for nombre in ("db.sqlite3", "desarrollo.sqlite3", "local.sqlite3")
}:
    raise ImproperlyConfigured("Usa una SQLITE_PATH exclusiva del servidor en producción.")

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ruta_sqlite,
    }
}

# Mantiene el tipo de las claves primarias de la migración inicial.
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "catalogo"
LOGOUT_REDIRECT_URL = "catalogo"

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


LANGUAGE_CODE = "es-cl"
TIME_ZONE = "America/Santiago"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = (BASE_DIR / (env("STATIC_ROOT") or "staticfiles")).resolve()
MEDIA_URL = "/media/"
MEDIA_ROOT = (BASE_DIR / (env("MEDIA_ROOT") or "media")).resolve()

if not DEBUG:
    for directorio in (STATIC_ROOT, MEDIA_ROOT):
        if BASE_DIR.is_relative_to(directorio) or ruta_sqlite.is_relative_to(directorio):
            raise ImproperlyConfigured("Los directorios públicos no deben contener el código ni SQLite.")
    if STATIC_ROOT.is_relative_to(MEDIA_ROOT) or MEDIA_ROOT.is_relative_to(STATIC_ROOT):
        raise ImproperlyConfigured("STATIC_ROOT y MEDIA_ROOT deben estar separados.")
