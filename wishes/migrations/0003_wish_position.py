from django.db import migrations, models
from django.db.models import F


def preserve_order(apps, schema_editor):
    Wish = apps.get_model("wishes", "Wish")
    positions = {}
    wishes = list(Wish.objects.using(schema_editor.connection.alias).order_by(
        "person_id", F("priority").asc(nulls_last=True), "id"
    ))
    for wish in wishes:
        wish.position = positions.get(wish.person_id, 0)
        positions[wish.person_id] = wish.position + 1
    Wish.objects.using(schema_editor.connection.alias).bulk_update(wishes, ["position"])


class Migration(migrations.Migration):
    dependencies = [("wishes", "0002_family_wishes")]
    operations = [
        migrations.AddField(
            model_name="wish",
            name="position",
            field=models.PositiveIntegerField(null=True, blank=True, editable=False),
        ),
        migrations.RunPython(preserve_order, migrations.RunPython.noop),
        migrations.RemoveField(model_name="wish", name="priority"),
    ]
