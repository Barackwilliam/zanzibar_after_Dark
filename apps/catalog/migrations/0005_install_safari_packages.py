"""Inaweka ngazi 3 za malazi na packages 5 za safari (brochure ya mteja) kwenye database iliyopo.

Kundi la Safari likiwepo, packages zinaongezwa ndani yake. Maelezo ya kundi yanabadilishwa tu kama bado ni
yale ya seed ya mwanzo (mteja hajayabadilisha). DB mpya inapata haya kupitia `seed_demo`.
"""

from django.db import migrations

OLD_DESCRIPTION_START = "See lions, elephants, and giraffes in Serengeti, Mikumi, and Nyerere."
OLD_STORY_START = "Zanzibar is the perfect base for a mainland safari."


def install(apps, schema_editor):
    from apps.catalog.packages import SAFARI_CATEGORY, install_levels, install_packages
    from apps.guest.stories import editorial_fields

    Category = apps.get_model("catalog", "Category")
    Experience = apps.get_model("catalog", "Experience")
    PriceLevel = apps.get_model("catalog", "PriceLevel")
    Price = apps.get_model("catalog", "Price")

    install_levels(PriceLevel)
    safari = Category.objects.filter(slug="safari").first()
    if safari is None:
        return
    install_packages(safari, Experience, PriceLevel, Price)

    changed = []
    if not safari.headline:
        safari.headline = SAFARI_CATEGORY["headline"]
        changed.append("headline")
    if safari.description.startswith(OLD_DESCRIPTION_START) or not safari.description:
        safari.description = SAFARI_CATEGORY["description"]
        changed.append("description")
    if safari.story.startswith(OLD_STORY_START) or not safari.story:
        for field, value in editorial_fields("safari").items():
            setattr(safari, field, value)
            changed.append(field)
    if changed:
        safari.save(update_fields=sorted(set(changed)))


class Migration(migrations.Migration):
    dependencies = [("catalog", "0004_packages_prices")]

    operations = [migrations.RunPython(install, migrations.RunPython.noop)]
