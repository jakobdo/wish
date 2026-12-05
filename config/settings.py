import json
import os

from django.core.exceptions import ImproperlyConfigured

SECRET_KEY = os.environ["DJANGO_SECRET_KEY"]
DEBUG = os.getenv("DJANGO_DEBUG") == "1"
ALLOWED_HOSTS = os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
LANGUAGE_CODE = "da"
TIME_ZONE = "Europe/Copenhagen"
USE_TZ = True

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "rest_framework",
    "wishes",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "wish"),
        "USER": os.getenv("POSTGRES_USER", "wish"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
    }
}

if os.getenv("DJANGO_TRUST_HTTPS_PROXY") == "1":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = os.getenv("DJANGO_SECURE_COOKIES") == "1"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator",
        "MinimumLengthValidator",
        "CommonPasswordValidator",
        "NumericPasswordValidator",
    )
]
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

WISH_OIDC_ISSUER = os.getenv("WISH_OIDC_ISSUER", "").rstrip("/")
WISH_OIDC_CLIENT_ID = os.getenv("WISH_OIDC_CLIENT_ID", "")
WISH_OIDC_CLIENT_SECRET = os.getenv("WISH_OIDC_CLIENT_SECRET", "")
WISH_OIDC_CALLBACK = os.getenv("WISH_OIDC_CALLBACK", "")
WISH_OIDC_ENABLED = all(
    (WISH_OIDC_ISSUER, WISH_OIDC_CLIENT_ID, WISH_OIDC_CLIENT_SECRET, WISH_OIDC_CALLBACK)
)
WISH_OIDC_OWNERS = json.loads(os.getenv("WISH_OIDC_OWNERS") or "{}")
if not isinstance(WISH_OIDC_OWNERS, dict) or any(
    not subject or type(person_id) is not int or person_id < 1
    for subject, person_id in WISH_OIDC_OWNERS.items()
):
    raise ImproperlyConfigured("WISH_OIDC_OWNERS skal knytte OIDC-subjekter til person-ID'er.")
