from django.contrib.auth import get_user_model
from django.test import TestCase

from .models import Person, Wish

ISSUER = "https://login.example.org/realms/family"


class WishOwnershipTests(TestCase):
    def setUp(self):
        self.owner = Person.objects.create(name="Anna")
        self.other = Person.objects.create(name="Jakob")
        self.own_wish = Wish.objects.create(person=self.owner, title="Bog")
        self.other_wish = Wish.objects.create(person=self.other, title="Spil")
        self.user = get_user_model().objects.create_user(username="family")
        override = self.settings(
            WISH_OIDC_ENABLED=True, WISH_OIDC_ISSUER=ISSUER,
            WISH_OIDC_OWNERS={"anna-subject": self.owner.pk},
        )
        override.enable()
        self.addCleanup(override.disable)

    def sign_in(self, subject="anna-subject"):
        self.client.force_login(self.user)
        session = self.client.session
        session["family_issuer"] = ISSUER
        session["family_subject"] = subject
        session.save()

    def patch_wish(self, wish, **data):
        return self.client.patch(f"/api/wishes/{wish.pk}/", data, content_type="application/json")

    def test_owner_can_manage_only_own_wishes(self):
        self.sign_in()
        self.assertEqual(self.patch_wish(self.own_wish, title="En ny bog").status_code, 200)
        self.assertEqual(self.patch_wish(self.other_wish, title="En ny bog").status_code, 403)
        self.assertEqual(self.patch_wish(self.own_wish, person=self.other.pk).status_code, 403)
        for person, expected in ((self.owner, 201), (self.other, 403)):
            with self.subTest(person=person):
                response = self.client.post("/api/wishes/", {"person": person.pk, "title": "Cykel"})
                self.assertEqual(response.status_code, expected)
        self.assertEqual(self.client.delete(f"/api/wishes/{self.other_wish.pk}/").status_code, 403)
        self.assertEqual(self.client.delete(f"/api/wishes/{self.own_wish.pk}/").status_code, 204)

    def test_owner_can_reorder_only_own_list(self):
        self.sign_in()
        for person, wish, expected in (
            (self.owner, self.own_wish, 204), (self.other, self.other_wish, 403),
        ):
            with self.subTest(person=person):
                response = self.client.put(
                    f"/api/people/{person.pk}/wish-order/",
                    {"wish_ids": [wish.pk]}, content_type="application/json",
                )
                self.assertEqual(response.status_code, expected)
        self.assertEqual(self.client.delete(f"/api/people/{self.owner.pk}/").status_code, 403)

    def test_public_reads_and_unlinked_identity_cannot_write(self):
        self.assertEqual(self.client.get("/api/wishes/").status_code, 200)
        self.assertEqual(self.patch_wish(self.own_wish, title="Ændret").status_code, 403)
        self.sign_in("unlinked-subject")
        self.assertEqual(self.patch_wish(self.own_wish, title="Ændret").status_code, 403)

    def test_existing_admin_can_edit_any_wish(self):
        self.user.is_staff = True
        self.user.save(update_fields=["is_staff"])
        self.client.force_login(self.user)
        self.assertEqual(self.patch_wish(self.other_wish, title="Ny titel").status_code, 200)

    def test_bulk_import_requires_admin(self):
        self.sign_in()
        payload = {
            "person": self.other.pk, "preview": False, "wishes": [{"title": "Cykel"}],
        }
        response = self.client.post("/api/wishes/import/", payload, content_type="application/json")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Wish.objects.count(), 2)
