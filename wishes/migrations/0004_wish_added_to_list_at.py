import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("wishes", "0003_wish_position")]
    operations = [
        migrations.AddField(
            model_name="wish",
            name="added_to_list_at",
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
    ]
