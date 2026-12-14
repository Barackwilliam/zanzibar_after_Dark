"""Tafsiri za mwanzo (de/it/fr/es/ru) kwa maudhui yaliyopo; maandishi yaliyobadilishwa na mteja hayaguswi."""

from django.db import migrations


def fill(apps, schema_editor):
    from apps.catalog.translation import install_seed_translations

    install_seed_translations(apps.get_model("catalog", "Category"), apps.get_model("catalog", "Experience"),
                              apps.get_model("catalog", "PriceLevel"), apps.get_model("core", "SiteSettings"))


class Migration(migrations.Migration):
    dependencies = [("catalog", "0007_translations"), ("core", "0002_translations")]
    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
