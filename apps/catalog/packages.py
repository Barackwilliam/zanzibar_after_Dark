"""
Packages za safari (Northern Circuit) kutoka kwenye brochure ya mteja, pamoja na ngazi 3 za malazi na bei.

Hii ni data ya MWANZO tu: inaingizwa na migration ya catalog 0005 (DB iliyopo) na `seed_demo` (DB mpya).
Baada ya hapo mteja anabadilisha kila kitu kwenye portal. `install_packages` inapokea model classes ili
ifanye kazi pia na historical models za migration.
"""

from decimal import Decimal
from pathlib import Path

from django.utils.text import slugify

IMAGES = Path(__file__).resolve().parent / "demo_images"
IMAGE_CREDIT = "Photo: Unsplash (placeholder)"

LEVELS = [
    ("Kaa Explorer", "Comfort lodge", "Real safari, best value"),
    ("After Dark Classic", "Best lodge", "Most popular, comfort and value"),
    ("Crab Royal VIP", "Premium lodge", "Private service, honeymoon and VIP"),
]

INCLUDED = "4x4 safari jeep\nDriver guide\nAccommodation\nAll meals\nDrinking water\nPark fees"

# Bei kwa mtu mmoja (USD): watu 2..6 -> (high, low) kwa kila ngazi, kwa mpangilio wa LEVELS.
PACKAGES = [
    {
        "name": "Tarangire, Ngorongoro & Maasai Village",
        "duration": "3 days",
        "summary": "Elephants, the Big 5 crater and an authentic Maasai village.",
        "tagline": "Elephants, the Big 5 crater and Maasai culture.",
        "highlights": "Big herds of elephants in Tarangire\nNgorongoro Crater: the Big 5 in one day\nAuthentic Maasai village cultural visit",
        "itinerary": "Day 1 | Arusha to Tarangire. Game drive, elephants and baobabs. Overnight in Karatu.\n"
                     "Day 2 | Ngorongoro Crater. Big 5 and picnic lunch. Overnight in Karatu.\n"
                     "Day 3 | Maasai village to Arusha. Culture, dance and traditional houses. Drive back.",
        "facts": "Duration | 3 days\nParks | Tarangire, Ngorongoro\nStarts and ends | Arusha",
        "prices": {
            2: [(1205, 965), (1445, 1155), (2045, 1635)],
            3: [(995, 795), (1235, 990), (1835, 1470)],
            4: [(890, 710), (1130, 905), (1730, 1385)],
            5: [(825, 660), (1065, 850), (1665, 1330)],
            6: [(785, 630), (1025, 820), (1625, 1300)],
        },
    },
    {
        "name": "Serengeti & Ngorongoro",
        "duration": "3 days",
        "summary": "The world-famous Serengeti, the Great Migration and the UNESCO crater.",
        "tagline": "World-famous Serengeti and the UNESCO crater.",
        "highlights": "World-famous Serengeti\nThe Great Migration (seasonal)\nNgorongoro Crater, a UNESCO site",
        "itinerary": "Day 1 | Arusha to Serengeti via Ngorongoro. Game drive on the way. Overnight in Serengeti.\n"
                     "Day 2 | Serengeti full day. Lions, leopards, cheetahs and wildebeest. Overnight in Serengeti.\n"
                     "Day 3 | Ngorongoro to Arusha. Crater game drive, then drive back to Arusha.",
        "facts": "Duration | 3 days\nParks | Serengeti, Ngorongoro\nStarts and ends | Arusha",
        "prices": {
            2: [(1290, 1030), (1550, 1245), (2210, 1770)],
            3: [(1060, 850), (1325, 1060), (1985, 1590)],
            4: [(945, 760), (1210, 970), (1870, 1495)],
            5: [(875, 700), (1140, 915), (1800, 1440)],
            6: [(830, 665), (1095, 875), (1755, 1405)],
        },
    },
    {
        "name": "Tarangire, Serengeti & Ngorongoro",
        "duration": "4 days",
        "summary": "The 3 best parks in one trip: elephants, lions and the Big 5.",
        "tagline": "Three great parks, one unforgettable trip.",
        "highlights": "The 3 best parks in one trip\nElephants, lions and the Big 5\nPerfect for a first safari",
        "itinerary": "Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\n"
                     "Day 2 | Tarangire to Serengeti. Game drive on the way. Overnight in Serengeti.\n"
                     "Day 3 | Serengeti full day of exploring. Overnight in Serengeti.\n"
                     "Day 4 | Ngorongoro to Arusha. Crater game drive, then back to Arusha.",
        "facts": "Duration | 4 days\nParks | Tarangire, Serengeti, Ngorongoro\nStarts and ends | Arusha",
        "prices": {
            2: [(1575, 1260), (1935, 1550), (2835, 2270)],
            3: [(1315, 1050), (1675, 1340), (2575, 2060)],
            4: [(1185, 950), (1545, 1235), (2445, 1955)],
            5: [(1105, 885), (1465, 1170), (2365, 1890)],
            6: [(1055, 845), (1415, 1130), (2315, 1850)],
        },
    },
    {
        "name": "Classic Northern Circuit",
        "badge": "Best seller",
        "duration": "5 days",
        "summary": "The classic circuit with 2 full days in the Serengeti, at a relaxed pace.",
        "tagline": "The classic, with two full days in the Serengeti.",
        "highlights": "The classic Northern Circuit\n2 full days in the Serengeti\nRelaxed pace, no rush",
        "itinerary": "Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\n"
                     "Day 2 | Tarangire to Serengeti. Drive to the Serengeti. Overnight in Serengeti.\n"
                     "Day 3 | Serengeti full day of game drives. Overnight in Serengeti.\n"
                     "Day 4 | Serengeti to Ngorongoro. Morning drive, then to Ngorongoro. Overnight in Karatu.\n"
                     "Day 5 | Ngorongoro to Arusha. Crater game drive, return to Arusha.",
        "facts": "Duration | 5 days\nParks | Tarangire, Serengeti, Ngorongoro\nStarts and ends | Arusha",
        "prices": {
            2: [(1910, 1530), (2390, 1910), (3590, 2870)],
            3: [(1635, 1310), (2115, 1690), (3315, 2650)],
            4: [(1495, 1195), (1975, 1580), (3175, 2540)],
            5: [(1410, 1130), (1890, 1510), (3090, 2470)],
            6: [(1355, 1085), (1835, 1470), (3035, 2430)],
        },
    },
    {
        "name": "VIP Northern Circuit + Maasai Village",
        "duration": "5 days",
        "summary": "Everything in the Classic safari plus a Maasai cultural visit. Best for families and couples.",
        "tagline": "The Classic safari, plus Maasai culture.",
        "highlights": "Everything in the Classic Northern Circuit\nPlus a Maasai cultural experience\nBest for families and couples",
        "itinerary": "Day 1 | Arusha to Tarangire. Game drive. Overnight in Karatu.\n"
                     "Day 2 | Tarangire to Serengeti. Drive to the Serengeti. Overnight in Serengeti.\n"
                     "Day 3 | Serengeti full day of game drives. Overnight in Serengeti.\n"
                     "Day 4 | Serengeti to Ngorongoro. Morning drive, then to Ngorongoro. Overnight in Karatu.\n"
                     "Day 5 | Ngorongoro, Maasai village and Arusha. Crater and Maasai village, then drive back.",
        "facts": "Duration | 5 days\nParks | Tarangire, Serengeti, Ngorongoro\nCulture | Maasai village\nStarts and ends | Arusha",
        "prices": {
            2: [(1970, 1575), (2450, 1960), (3650, 2920)],
            3: [(1695, 1355), (2175, 1740), (3375, 2700)],
            4: [(1555, 1245), (2035, 1630), (3235, 2590)],
            5: [(1470, 1175), (1950, 1560), (3150, 2520)],
            6: [(1415, 1130), (1895, 1515), (3095, 2475)],
        },
    },
]

# Kundi la Safari: misimu na masharti ya malipo (kutoka brochure).
SAFARI_CATEGORY = {
    "headline": "Northern Circuit Safaris",
    "description": "Serengeti, Ngorongoro and Tarangire. 100% private safaris with a local team, "
                   "in 3 levels of comfort, with clear prices for 2 to 6 people.",
    "facts": "High season | 1 Jun – 31 Oct and 20 Dec – 10 Jan\n"
             "Low season | 1 Mar – 31 May (about 20% lower)\n"
             "Early bird | Book 6+ months ahead and pay the deposit: extra 5% off (high season)",
    "faq": "How do I confirm my safari? | Pay a 30% deposit to confirm. The balance (70%) is due 30 days before the safari. "
           "PayPal, Visa and Apple Pay are accepted.\n"
           "What if I cancel? | 60 days or more before: 90% refund. 30 to 59 days: 50%. 15 to 29 days: 25%. "
           "Less than 14 days: no refund.\n"
           "What if you cancel? | You get a 100% refund or a free move to another date.\n"
           "Are the safaris private? | Yes. Every safari is 100% private, you never join another group.",
}


def install_levels(PriceLevel) -> dict:
    levels = {}
    for order, (name, lodge, description) in enumerate(LEVELS, start=1):
        level, _ = PriceLevel.objects.get_or_create(
            name=name, defaults={"lodge": lodge, "description": description, "sort_order": order * 10})
        levels[name] = level
    return levels


def install_packages(category, Experience, PriceLevel, Price, with_images: bool = True) -> int:
    """Inaongeza packages kwenye kundi la Safari (zilizopo haziguswi). Inarudisha idadi ya mpya."""
    from django.core.files.base import ContentFile

    from apps.core.images import optimize_image_fields

    levels = [install_levels(PriceLevel)[name] for name, _, _ in LEVELS]
    created_count = 0
    for order, data in enumerate(PACKAGES, start=1):
        slug = slugify(data["name"])[:110]
        experience, created = Experience.objects.get_or_create(
            category=category, slug=slug,
            defaults={
                "name": data["name"], "badge": data.get("badge", ""), "duration": data["duration"],
                "summary": data["summary"], "tagline": data["tagline"], "highlights": data["highlights"],
                "itinerary": data["itinerary"], "included": INCLUDED, "facts": data["facts"],
                "sort_order": order * 10, "image_credit": IMAGE_CREDIT,
                "price_from": min(Decimal(low) for row in data["prices"].values() for _, low in row),
            },
        )
        if not created:
            continue
        created_count += 1
        path = IMAGES / f"{slug}.webp"
        if with_images and path.exists():
            experience.image = ContentFile(path.read_bytes(), name=path.name)
            optimize_image_fields(experience, "image", "image_small")
            experience.save()
        for people, row in data["prices"].items():
            for level, (high, low) in zip(levels, row):
                Price.objects.create(experience=experience, level=level, people=people,
                                     high=Decimal(high), low=Decimal(low))
    return created_count
