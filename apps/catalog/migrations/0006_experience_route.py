"""Field ya route (ramani ya live route) + data ya brochure mpya kwenye DB iliyopo.

Kila kitu kinabadilishwa tu kama bado ni maandishi ya seed ya zamani (mteja hajayabadilisha):
njia za packages 5, majina ya ngazi (Budget/Middle/Luxury), ratiba kamili, misimu na masharti ya malipo.
"""

from django.db import migrations, models
from django.utils.text import slugify

# Maandishi ya seed ya zamani (kabla ya brochure mpya), kwa kulinganisha.
OLD_ITINERARY = {'tarangire-ngorongoro-maasai-village': 'Day 1 | Arusha to Tarangire. Game drive, elephants and baobabs. Overnight in Karatu.\nDay 2 | Ngorongoro Crater. Big 5 and picnic lunch. Overnight in Karatu.\nDay 3 | Maasai village to Arusha. Culture, dance and traditional houses. Drive back.', 'serengeti-ngorongoro': 'Day 1 | Arusha to Serengeti via Ngorongoro. Game drive on the way. Overnight in Serengeti.\nDay 2 | Serengeti full day. Lions, leopards, cheetahs and wildebeest. Overnight in Serengeti.\nDay 3 | Ngorongoro to Arusha. Crater game drive, then drive back to Arusha.', 'tarangire-serengeti-ngorongoro': 'Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\nDay 2 | Tarangire to Serengeti. Game drive on the way. Overnight in Serengeti.\nDay 3 | Serengeti full day of exploring. Overnight in Serengeti.\nDay 4 | Ngorongoro to Arusha. Crater game drive, then back to Arusha.', 'classic-northern-circuit': 'Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\nDay 2 | Tarangire to Serengeti. Drive to the Serengeti. Overnight in Serengeti.\nDay 3 | Serengeti full day of game drives. Overnight in Serengeti.\nDay 4 | Serengeti to Ngorongoro. Morning drive, then to Ngorongoro. Overnight in Karatu.\nDay 5 | Ngorongoro to Arusha. Crater game drive, return to Arusha.', 'vip-northern-circuit-maasai-village': 'Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\nDay 2 | Tarangire to Serengeti. Drive to the Serengeti. Overnight in Serengeti.\nDay 3 | Serengeti full day of game drives. Overnight in Serengeti.\nDay 4 | Serengeti to Ngorongoro. Morning drive, then to Ngorongoro. Overnight in Karatu.\nDay 5 | Ngorongoro, Maasai village and Arusha. Crater and Maasai village, then drive back.'}
OLD_CATEGORY = {'story': "Tanzania's Northern Circuit is the safari people dream about: the endless plains of the Serengeti, the wildlife-filled Ngorongoro Crater and the giant elephant herds of Tarangire.\n\nEvery safari is 100% private, run by our own local team, with the same parks, the same guide and the same 4x4 at every level. Only the lodge changes, so you choose the comfort that suits you: Kaa Explorer, After Dark Classic or Crab Royal VIP.", 'highlights': '100% private safari, no group joining\nReal price, no hidden costs\nLocal team, direct operator\nSafari and Zanzibar in one company, with a free sunset cruise\nFast answers on WhatsApp, 24/7\nFlexible and honest: tell us what you wish', 'facts': 'High season | 1 Jun – 31 Oct and 20 Dec – 10 Jan\nLow season | 1 Mar – 31 May (about 20% lower)\nEarly bird | Book 6+ months ahead and pay the deposit: extra 5% off (high season)', 'faq': 'How do I confirm my safari? | Pay a 30% deposit to confirm. The balance (70%) is due 30 days before the safari. PayPal, Visa and Apple Pay are accepted.\nWhat if I cancel? | 60 days or more before: 90% refund. 30 to 59 days: 50%. 15 to 29 days: 25%. Less than 14 days: no refund.\nWhat if you cancel? | You get a 100% refund or a free move to another date.\nAre the safaris private? | Yes. Every safari is 100% private, you never join another group.'}


def update(apps, schema_editor):
    from apps.catalog.packages import LEVELS, OLD_LEVEL_NAMES, PACKAGES
    from apps.guest.stories import editorial_fields

    Category = apps.get_model("catalog", "Category")
    Experience = apps.get_model("catalog", "Experience")
    PriceLevel = apps.get_model("catalog", "PriceLevel")

    lodges = {name: (lodge, description) for name, lodge, description in LEVELS}
    for old_name, new_name in OLD_LEVEL_NAMES.items():
        level = PriceLevel.objects.filter(name=old_name).first()
        if level and not PriceLevel.objects.filter(name=new_name).exists():
            level.name = new_name
            level.lodge = lodges[new_name][0]
            level.save(update_fields=["name", "lodge"])

    for data in PACKAGES:
        slug = slugify(data["name"])[:110]
        for exp in Experience.objects.filter(category__slug="safari", slug=slug):
            changed = []
            if not exp.route and data.get("route"):
                exp.route = data["route"]
                changed.append("route")
            if exp.itinerary == OLD_ITINERARY.get(slug) and exp.itinerary != data["itinerary"]:
                exp.itinerary = data["itinerary"]
                changed.append("itinerary")
            if changed:
                exp.save(update_fields=changed)

    safari = Category.objects.filter(slug="safari").first()
    if safari:
        new = editorial_fields("safari")
        changed = []
        for field, old_value in OLD_CATEGORY.items():
            if getattr(safari, field) == old_value and new[field] != old_value:
                setattr(safari, field, new[field])
                changed.append(field)
        if changed:
            safari.save(update_fields=changed)




class Migration(migrations.Migration):

    dependencies = [
        ("catalog", "0005_install_safari_packages"),
    ]

    operations = [
        migrations.AddField(
            model_name="experience",
            name="route",
            field=models.TextField(
                blank=True,
                help_text="Route for the live map: one line per day, places separated by >. Example: Arusha > Tarangire > Karatu. A day with one place (Serengeti) is a full day there. Known places: Arusha, Tarangire, Karatu, Ngorongoro, Serengeti, Maasai village, Manyara, Mto wa Mbu.",
            ),
        ),
        migrations.RunPython(update, migrations.RunPython.noop),
    ]
