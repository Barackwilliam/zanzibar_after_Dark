"""Inajaza maelezo ya kurasa za huduma zilizopo (kwa slug) ili mteja ayakute tayari kwenye portal.

Inagusa fields tupu tu, kwa hiyo haiandiki juu ya maelezo ambayo mteja ameshaandika.
"""

from django.db import migrations

FIELDS = ("tagline", "story", "highlights", "itinerary", "included", "bring", "facts", "faq")


def fill(apps, schema_editor):
    from apps.guest.stories import editorial_fields

    for model_name in ("Category", "Experience"):
        for obj in apps.get_model("catalog", model_name).objects.all():
            data = editorial_fields(obj.slug)
            changed = [f for f in FIELDS if data.get(f) and not getattr(obj, f)]
            for f in changed:
                setattr(obj, f, data[f])
            if changed:
                obj.save(update_fields=changed)


class Migration(migrations.Migration):
    dependencies = [("catalog", "0002_detail_page_fields")]

    operations = [migrations.RunPython(fill, migrations.RunPython.noop)]
