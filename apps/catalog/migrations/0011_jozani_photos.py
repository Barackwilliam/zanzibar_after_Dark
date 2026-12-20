"""Picha za Jozani + Salaam Cave (za mteja) kwa DB iliyopo; tours zenye picha tayari haziguswi."""

from django.db import migrations


def photos(apps, schema_editor):
    from apps.catalog.tours import install_second_photos

    install_second_photos(apps.get_model("catalog", "Experience"))


class Migration(migrations.Migration):
    dependencies = [("catalog", "0010_experience_image_2")]
    operations = [migrations.RunPython(photos, migrations.RunPython.noop)]
