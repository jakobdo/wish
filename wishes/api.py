from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core.validators import URLValidator
from django.db import transaction
from django.db.models import Count, F
from django.http import JsonResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods
from rest_framework import permissions, serializers, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from .models import Person, Wish, WishLink
from .oidc import owner_id


def is_admin(user):
    return user.is_authenticated and user.is_staff


@never_cache
@csrf_protect
@require_http_methods(["GET", "POST", "DELETE"])
def session(request):
    if request.method == "POST":
        user = authenticate(
            request, username=request.POST.get("username"), password=request.POST.get("password")
        )
        if user is None or not is_admin(user):
            return JsonResponse({"error": "Forkert brugernavn eller adgangskode."}, status=401)
        login(request, user)
    elif request.method == "DELETE":
        logout(request)
    return JsonResponse({
        "admin": is_admin(request.user),
        "personId": owner_id(request),
        "passkeyEnabled": settings.WISH_OIDC_ENABLED,
        "csrfToken": get_token(request),
    })


class PublicReadAdminWrite(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.method in permissions.SAFE_METHODS or is_admin(request.user)


class PublicReadOwnerWrite(permissions.BasePermission):
    def has_permission(self, request, view):
        return (
            request.method in permissions.SAFE_METHODS
            or is_admin(request.user)
            or owner_id(request) is not None
        )

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS or is_admin(request.user):
            return True
        person_id = obj.pk if isinstance(obj, Person) else obj.person_id
        return owner_id(request) == person_id


class PersonSerializer(serializers.ModelSerializer):
    wish_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Person
        fields = ["id", "name", "wish_count"]


class LinkSerializer(serializers.ModelSerializer):
    url = serializers.URLField(max_length=2048, validators=[URLValidator(schemes=["http", "https"])])

    class Meta:
        model = WishLink
        fields = ["label", "url"]


class WishSerializer(serializers.ModelSerializer):
    links = LinkSerializer(many=True, required=False, max_length=20)

    class Meta:
        model = Wish
        fields = ["id", "person", "title", "notes", "price_min", "price_max", "links"]
        extra_kwargs = {
            "price_min": {"min_value": 0},
            "price_max": {"min_value": 0},
        }

    def validate(self, attrs):
        minimum = attrs.get("price_min", getattr(self.instance, "price_min", None))
        maximum = attrs.get("price_max", getattr(self.instance, "price_max", None))
        if maximum is not None and (minimum is None or maximum < minimum):
            raise serializers.ValidationError(
                {"price_max": "Angiv en pris fra sammen med en pris til, og sæt den laveste først."}
            )
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        links = validated_data.pop("links", [])
        wish = super().create(validated_data)
        WishLink.objects.bulk_create([WishLink(wish=wish, **link) for link in links])
        return wish

    @transaction.atomic
    def update(self, instance, validated_data):
        links = validated_data.pop("links", None)
        person = validated_data.get("person")
        if person is not None and person.pk != instance.person_id:
            validated_data["position"] = None
            validated_data["added_to_list_at"] = timezone.now()
        wish = super().update(instance, validated_data)
        if links is not None:
            wish.links.all().delete()
            WishLink.objects.bulk_create([WishLink(wish=wish, **link) for link in links])
        return wish


class WishOrderSerializer(serializers.Serializer):
    wish_ids = serializers.ListField(child=serializers.IntegerField(min_value=1))


class WishImportSerializer(serializers.Serializer):
    person = serializers.PrimaryKeyRelatedField(queryset=Person.objects.all())
    preview = serializers.BooleanField()
    wishes = serializers.ListField(child=serializers.DictField(), min_length=1, max_length=100)


class PersonViewSet(viewsets.ModelViewSet):
    queryset = Person.objects.annotate(wish_count=Count("wishes")).order_by("id")
    serializer_class = PersonSerializer
    permission_classes = [PublicReadAdminWrite]

    @action(
        detail=True, methods=["put"], url_path="wish-order",
        permission_classes=[PublicReadOwnerWrite],
    )
    @transaction.atomic
    def wish_order(self, request, pk=None):
        person = self.get_object()
        serializer = WishOrderSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["wish_ids"]
        wishes = {
            wish.pk: wish
            for wish in person.wishes.select_for_update().order_by("id")
        }
        if len(ids) != len(wishes) or set(ids) != wishes.keys():
            return Response({"detail": "Ønskelisten er ændret. Opdater siden og prøv igen."}, status=409)

        for position, wish_id in enumerate(ids):
            wishes[wish_id].position = position
        Wish.objects.bulk_update(wishes.values(), ["position"])
        return Response(status=204)


class WishViewSet(viewsets.ModelViewSet):
    queryset = Wish.objects.prefetch_related("links").order_by(
        "person_id", F("position").asc(nulls_last=True), "added_to_list_at", "id"
    )
    serializer_class = WishSerializer
    permission_classes = [PublicReadOwnerWrite]

    def _check_destination(self, serializer):
        person = serializer.validated_data.get("person")
        if person is not None and not is_admin(self.request.user):
            if person.pk != owner_id(self.request):
                raise PermissionDenied("Du kan kun redigere din egen ønskeliste.")

    def perform_create(self, serializer):
        self._check_destination(serializer)
        super().perform_create(serializer)

    def perform_update(self, serializer):
        self._check_destination(serializer)
        super().perform_update(serializer)

    @action(
        detail=False, methods=["post"], url_path="import",
        permission_classes=[PublicReadAdminWrite],
    )
    @transaction.atomic
    def import_wishes(self, request):
        batch = WishImportSerializer(data=request.data)
        batch.is_valid(raise_exception=True)
        person = batch.validated_data["person"]
        rows = []
        errors = []
        for index, item in enumerate(batch.validated_data["wishes"], start=1):
            row = self.get_serializer(data={**item, "person": person.pk})
            if row.is_valid():
                rows.append(row)
            else:
                errors.extend(
                    f"Ønske {index} ({field}): {messages}"
                    for field, messages in row.errors.items()
                )
        if errors:
            return Response({"wishes": errors}, status=400)
        if batch.validated_data["preview"]:
            return Response([row.data for row in rows])
        for row in rows:
            row.save()
        return Response([row.data for row in rows], status=201)

    def get_queryset(self):
        queryset = super().get_queryset()
        if self.action in {"update", "partial_update"}:
            return queryset.select_for_update()
        return queryset

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)
