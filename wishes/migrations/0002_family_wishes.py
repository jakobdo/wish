from django.db import migrations


class Migration(migrations.Migration):
    # Keep the migration for databases initialized before family data was moved
    # to a separately imported fixture.
    dependencies = [("wishes", "0001_initial")]
    operations = []
