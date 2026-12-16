"""
Django settings for grill_ekstraklasa project.



For more information on this file, see
https://docs.djangoproject.com/en/5.1/topics/settings/

For the full list of settings and their values, see
https://docs.djangoproject.com/en/5.1/ref/settings/
"""

from pathlib import Path

from decouple import Csv, config

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Konfiguracja wyłącznie ze zmiennych środowiskowych (lub backend/.env); wzór: env.example.
# Brak SECRET_KEY = błąd startu. DEBUG domyślnie wyłączony.

SECRET_KEY = config("SECRET_KEY")
DEBUG = config("DEBUG", default=False, cast=bool)

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1", cast=Csv())
# Nazwy, pod którymi backend widzą inne kontenery i healthcheck (np. backend,127.0.0.1) — ustawia compose.
ALLOWED_HOSTS += config("INTERNAL_ALLOWED_HOSTS", default="", cast=Csv())

# Wyłączamy wymuszanie slasha na końcu URL
APPEND_SLASH = False

# W produkcji frontend i API są pod jedną domeną (reverse proxy), więc CORS zwykle zostaje pusty.
CORS_ALLOWED_ORIGINS = config("CORS_ALLOWED_ORIGINS", default="", cast=Csv())
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())

# Ustawienia CORS dla łatwiejszej pracy w trybie deweloperskim
CORS_ALLOW_ALL_ORIGINS = DEBUG  # Pozwól na wszystkie źródła w trybie debug
CORS_ALLOW_CREDENTIALS = True  # Pozwól na przesyłanie ciasteczek przy CORS
CORS_ALLOW_METHODS = ["DELETE", "GET", "OPTIONS", "PATCH", "POST", "PUT"]
CORS_ALLOW_HEADERS = [
    "accept",
    "accept-encoding",
    "authorization",
    "content-type",
    "dnt",
    "origin",
    "user-agent",
    "x-csrftoken",
    "x-requested-with",
]

# Za reverse proxy z HTTPS (Caddy ustawia X-Forwarded-Proto).
if config("BEHIND_HTTPS_PROXY", default=False, cast=bool):
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Ciasteczka sesji/CSRF (logowanie do /admin/) tylko po HTTPS; lokalny test po HTTP: SECURE_COOKIES=False.
SECURE_COOKIES = config("SECURE_COOKIES", default=not DEBUG, cast=bool)
SESSION_COOKIE_SECURE = SECURE_COOKIES
CSRF_COOKIE_SECURE = SECURE_COOKIES
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# Application definition

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "rest_framework",
    "rest_framework.authtoken",
    "django_filters",
    "corsheaders",
    "drf_yasg",
    "core",
    "players",
    "clubs",
    "comments",
    "ratings",
    "matches",
    "chat",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "grill_ekstraklasa.urls"
APPEND_SLASH = False

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "grill_ekstraklasa.wsgi.application"

# Database
# https://docs.djangoproject.com/en/5.1/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME"),
        "USER": config("DB_USER"),
        "PASSWORD": config("DB_PASSWORD"),
        "HOST": config("DB_HOST"),
        "PORT": config("DB_PORT", default=5432, cast=int),
        "CONN_MAX_AGE": config("DB_CONN_MAX_AGE", default=60, cast=int),
        "CONN_HEALTH_CHECKS": True,
    }
}

# Pliki statyczne (collectstatic w obrazie, serwuje WhiteNoise) i media (wolumen; w produkcji serwuje
# je reverse proxy z katalogu MEDIA_ROOT). MEDIA_URL może być pełnym adresem (https://domena/media/),
# żeby API zwracało absolutne linki niezależnie od tego, czy pyta przeglądarka, czy serwer Next.js.
STATIC_URL = "/static/"
STATIC_ROOT = Path(config("STATIC_ROOT", default=str(BASE_DIR / "staticfiles")))
MEDIA_URL = config("MEDIA_URL", default="/media/")
MEDIA_ROOT = Path(config("MEDIA_ROOT", default=str(BASE_DIR / "media")))
# Awaryjnie: Django serwuje /media/ sam (bez reverse proxy, np. lokalny test). Nie dla produkcji.
SERVE_MEDIA = config("SERVE_MEDIA", default=DEBUG, cast=bool)

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}

FILE_UPLOAD_PERMISSIONS = 0o644

# Odpowiedzi AI pod komentarzami (Gemini). Domyślnie wyłączone; bez klucza aplikacja działa normalnie.
AI_COMMENT_REPLIES_ENABLED = config("AI_COMMENT_REPLIES_ENABLED", default=False, cast=bool)
GEMINI_API_KEY = config("GEMINI_API_KEY", default="")
GEMINI_MODELS = config(
    "GEMINI_MODELS",
    default="gemini-2.5-flash-lite,gemini-2.5-flash,gemini-flash-latest",
    cast=Csv(),
)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": config("LOG_LEVEL", default="INFO")},
}


# Password validation
# https://docs.djangoproject.com/en/5.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Default primary key field type
# https://docs.djangoproject.com/en/5.1/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {
    "DEFAULT_FILTER_BACKENDS": ["django_filters.rest_framework.DjangoFilterBackend"],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.TokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    # Domyślnie wymagaj autoryzacji do wszystkich endpointów
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}
