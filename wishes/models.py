from django.core.validators import URLValidator
from django.db import models


class Person(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["id"]


class Wish(models.Model):
    person = models.ForeignKey(Person, related_name="wishes", on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    notes = models.TextField(blank=True, max_length=2000)
    position = models.PositiveIntegerField(null=True, blank=True, editable=False)
    added_to_list_at = models.DateTimeField(auto_now_add=True)
    price_min = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    price_max = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)


class WishLink(models.Model):
    wish = models.ForeignKey(Wish, related_name="links", on_delete=models.CASCADE)
    label = models.CharField(max_length=200)
    url = models.URLField(max_length=2048, validators=[URLValidator(schemes=["http", "https"])])

    class Meta:
        ordering = ["id"]
