import hashlib

from authlib.integrations.base_client import OAuthError
from authlib.integrations.django_client import OAuth
from authlib.jose.errors import JoseError as AuthlibJoseError
from django.conf import settings
from django.contrib.auth import get_user_model, login
from django.http import Http404
from django.shortcuts import redirect
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from joserfc.errors import JoseError
from requests.exceptions import RequestException

from .models import Person

oauth = OAuth()
if settings.WISH_OIDC_ENABLED:
    oauth.register(
        "family",
        client_id=settings.WISH_OIDC_CLIENT_ID,
        client_secret=settings.WISH_OIDC_CLIENT_SECRET,
        server_metadata_url=settings.WISH_OIDC_ISSUER + "/.well-known/openid-configuration",
        client_kwargs={"scope": "openid", "code_challenge_method": "S256"},
    )


def owner_id(request):
    if not request.user.is_authenticated or not settings.WISH_OIDC_ENABLED:
        return None
    if request.session.get("family_issuer") != settings.WISH_OIDC_ISSUER:
        return None
    return settings.WISH_OIDC_OWNERS.get(request.session.get("family_subject"))


@never_cache
@require_GET
def start(request):
    if not settings.WISH_OIDC_ENABLED:
        raise Http404
    try:
        # Ask the provider to authenticate even after the local session was signed out.
        return oauth.family.authorize_redirect(request, settings.WISH_OIDC_CALLBACK, prompt="login")
    except (OAuthError, RequestException):
        return redirect("/?login=failed")


@never_cache
@require_GET
def callback(request):
    if not settings.WISH_OIDC_ENABLED:
        raise Http404
    try:
        token = oauth.family.authorize_access_token(request)
        identity = token.get("userinfo") if token.get("id_token") else None
    except (OAuthError, AuthlibJoseError, JoseError, RequestException):
        return redirect("/?login=failed")

    if not identity or identity.get("iss") != settings.WISH_OIDC_ISSUER:
        return redirect("/?login=failed")
    subject = identity.get("sub")
    if not isinstance(subject, str) or not subject:
        return redirect("/?login=failed")
    person_id = settings.WISH_OIDC_OWNERS.get(subject)
    if person_id is None or not Person.objects.filter(pk=person_id).exists():
        return redirect("/?login=unlinked")

    digest = hashlib.sha256(f"{settings.WISH_OIDC_ISSUER}\n{subject}".encode()).hexdigest()
    user, _ = get_user_model().objects.get_or_create(
        username=f"oidc:{digest}", defaults={"password": "!"},
    )
    if not user.is_active or user.is_staff or user.is_superuser or user.has_usable_password():
        return redirect("/?login=failed")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    request.session["family_issuer"] = settings.WISH_OIDC_ISSUER
    request.session["family_subject"] = subject
    return redirect("/")
