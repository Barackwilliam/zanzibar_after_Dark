"""Tours 9 za juu (marekebisho ya mteja) + tafsiri zake kwenye DB iliyopo. Zilizopo hazirudiwi."""

from django.db import migrations


def install(apps, schema_editor):
    from apps.catalog.tours import install_tours
    from apps.catalog.translation import install_seed_translations

    Category, Experience = apps.get_model("catalog", "Category"), apps.get_model("catalog", "Experience")
    if not Category.objects.filter(slug="safari").exists():
        return  # DB mpya: seed_demo inaweka kila kitu
    install_tours(Category, Experience)
    install_seed_translations(Category, Experience, apps.get_model("catalog", "PriceLevel"),
                              apps.get_model("core", "SiteSettings"))


class Migration(migrations.Migration):
    dependencies = [("catalog", "0008_fill_translations")]
    operations = [migrations.RunPython(install, migrations.RunPython.noop)]
