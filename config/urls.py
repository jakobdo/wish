from django.urls import include, path
from rest_framework.routers import SimpleRouter

from wishes import oidc
from wishes.api import PersonViewSet, WishViewSet, session

router = SimpleRouter()
router.register("people", PersonViewSet)
router.register("wishes", WishViewSet)

urlpatterns = [
    path("api/session/", session),
    path("api/login/", oidc.start),
    path("api/login/callback/", oidc.callback),
    path("api/", include(router.urls)),
]
