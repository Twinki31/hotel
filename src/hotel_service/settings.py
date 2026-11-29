import os

from .config import PROJECT_ROOT, settings

BASE_DIR = PROJECT_ROOT

SECRET_KEY = settings.django_secret_key
DEBUG = settings.django_debug
ALLOWED_HOSTS = settings.allowed_hosts

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "booking",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "hotel_service.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]

WSGI_APPLICATION = "hotel_service.wsgi.application"

if os.getenv("DJANGO_USE_SQLITE") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "test.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": settings.postgres_db,
            "USER": settings.postgres_user,
            "PASSWORD": settings.postgres_password,
            "HOST": settings.postgres_host,
            "PORT": settings.postgres_port,
            "CONN_MAX_AGE": 60,
        }
    }

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
