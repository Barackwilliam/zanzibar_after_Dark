"""
Tours 9 za juu ("Top tours") kutoka kwa marekebisho ya mteja, kwa mpangilio wake (usibadilishe mpangilio).

Tour = huduma yenye bei moja (`price_from`) bila jedwali la bei. Zinaonekana juu ya ukurasa wa QR kwa kadi moja
ya mtindo mmoja. Mikumi Safari iko kwenye kundi la Safari (rangi ya beige), nyingine 8 kwenye "Zanzibar Tours"
(nyeupe + turquoise). Safari Blue na Sunset Dhow zinahamishwa kutoka Excursions (zinabaki na maelezo yake).

Data ya MWANZO tu: migration ya catalog 0009 (DB iliyopo) na `seed_demo` (DB mpya). Mteja anabadilisha kila kitu
kwenye portal. `install_tours` inapokea model classes ili ifanye kazi pia na historical models za migration.
"""

from decimal import Decimal
from pathlib import Path

IMAGES = Path(__file__).resolve().parent / "demo_images"
CLIENT_CREDIT = "Photo: Zanzibar After Dark"

TOURS_CATEGORY = {
    "slug": "zanzibar-tours", "name": "Zanzibar Tours", "headline": "Top tours",
    "description": "Small groups · Pickup included · Free cancellation up to 24h before",
}

# Lebo za "Quick facts" ambazo kadi ya tour inazisoma (lugha zote): Pickup = mahali pa kuchukuliwa,
# Price = kipimo cha bei badala ya "per person" (mfano Kite: "per 3-day course").
FACT_LABELS = {
    "pickup": {"en": "Pickup", "de": "Abholung", "it": "Prelievo", "fr": "Prise en charge", "es": "Recogida", "ru": "Трансфер"},
    "price": {"en": "Price", "de": "Preis", "it": "Prezzo", "fr": "Prix", "es": "Precio", "ru": "Цена"},
}


def _facts(pickup: str, price: str = "") -> str:
    return "\n".join(f"{label} | {value}" for label, value in (("Pickup", pickup), ("Price", price)) if value)


# Orodha ya mteja ("Top 9 tours", tumia mpangilio na bei hizi hasa). `old` = slug ya zamani kwenye Excursions
# (inahamishwa badala ya kunakiliwa, maelezo yake yanabaki).
TOURS = [
    dict(slug="mikumi-safari", cat="safari", name="Mikumi Safari by Flight", price=445, duration="10 hours",
         badge="Best seller", image="mikumi-safari", image_2="mikumi-safari-2",
         summary="Fly from Zanzibar to Mikumi National Park for a game drive among lions, elephants, giraffes and zebras, back the same day.",
         included="Return flights\nPark fees\nLunch\nGuide\nGame drive", facts=_facts("All hotels")),
    dict(slug="mnemba-snorkeling", cat="zanzibar-tours", name="Mnemba Snorkeling + Dolphin", price=50, duration="4 hours",
         badge="#1 water activity", image="mnemba-snorkeling", image_2="mnemba-snorkeling-2",
         summary="Snorkel the coral reef of Mnemba Atoll: crystal-clear turquoise water, tropical fish and, with luck, dolphins.",
         included="Boat\nSnorkeling gear\nFruits\nWater\nGuide\nMarine fee", facts=_facts("Nungwi & Kendwa")),
    dict(slug="stone-town-spice-prison-island", cat="zanzibar-tours", name="Stone Town + Spice + Prison", price=120,
         duration="7 to 8 hours", badge="Most booked combo", image="stone-town-combo", image_2="stone-town-combo-2",
         summary="Old Stone Town, a spice farm and the giant tortoises of Prison Island, all in one day.",
         included="Transport\nGuide\nEntrance fees\nLunch\nBoat", facts=_facts("All hotels")),
    dict(slug="jozani-forest-salaam-cave", cat="zanzibar-tours", name="Jozani + Salaam Cave", price=55, duration="5 hours",
         badge="Family favourite", image="jozani-colobus", image_2="jozani-colobus-2",
         summary="Red colobus monkeys in Jozani Forest, then a swim with turtles in the natural pool of Salaam Cave.",
         included="Transport\nGuide\nEntrance\nSwim with turtles", facts=_facts("All hotels")),
    dict(slug="safari-blue-paradise", cat="zanzibar-tours", name="Safari Blue", price=110, duration="Full day",
         badge="Classic Zanzibar", image="safari-blue-dhow", image_2="safari-blue-dhow-2", old="safari-blue-paradise",
         summary="Sail by dhow from Fumba, snorkel coral gardens and feast on a seafood BBQ on a sandbank.",
         included="Dhow\nSnorkeling\nSeafood BBQ\nFruits\nDrinks", facts=_facts("All hotels")),
    dict(slug="sunset-cruise-magic", cat="zanzibar-tours", name="Sunset Dhow Cruise", price=35, duration="2 hours",
         badge="Romantic", image="sunset-dhow", image_2="sunset-dhow-2", old="sunset-cruise-magic",
         summary="Watch the sky turn gold from a traditional dhow as the sun sets over the ocean.",
         included="Traditional dhow\nSoda\nSnacks\nSunset views", facts=_facts("Nungwi & Kendwa")),
    dict(slug="quad-bike", cat="zanzibar-tours", name="Quad Bike Adventure", price=110, duration="2.5 hours",
         badge="Adventure", image="quad-bike", image_2="quad-bike-2",
         summary="Ride a quad bike along village tracks, farms and the countryside of Zanzibar, with a guide leading the way.",
         included="Quad bike\nHelmet\nGuide\nVillage visit", facts=_facts("Nungwi area")),
    dict(slug="jet-ski-drone-video", cat="zanzibar-tours", name="Jet Ski + Drone Photos", price=90, duration="1 hour",
         badge="Instagram favourite", image="jet-ski-drone",
         summary="Ride a jet ski over the turquoise water, with drone photos and video of your ride to keep.",
         included="Jet ski\nLife jacket\nDrone photos and video", facts=_facts("Nungwi & Kendwa")),
    dict(slug="kite-surfing-paje", cat="zanzibar-tours", name="Kite Surfing Paje", price=400, duration="3 days (9 hours)",
         badge="Learn in paradise", image="kite-surfing",
         summary="A 3-day course with an IKO instructor in the shallow turquoise lagoon of Paje, with steady trade winds.",
         included="IKO instructor\nAll kite equipment\nTheory and practice",
         facts=_facts("On request", "per 3-day course")),
]
TEXT_FIELDS = ("name", "duration", "badge", "summary", "included", "facts")


def _attach(experience, image: str | None, field: str = "image") -> None:
    from django.core.files.base import ContentFile

    from apps.core.images import optimize_image_fields

    if field not in {f.name for f in experience._meta.get_fields()}:
        return  # historical model ya migration ya zamani (kabla ya image_2)
    path = IMAGES / f"{image}.webp" if image else None
    if path and path.exists():
        name = experience.slug if field == "image" else f"{experience.slug}-2"
        setattr(experience, field, ContentFile(path.read_bytes(), name=f"{name}.webp"))
        optimize_image_fields(experience, field, f"{field}_small")
        experience.image_credit = CLIENT_CREDIT


def install_second_photos(Experience) -> int:
    """Picha za tours zilizopo: kuu (kama haina) na ya pili (kama haina). Hazigusi picha za mteja."""
    changed = 0
    for tour in TOURS:
        experience = Experience.objects.filter(category__slug=tour["cat"], slug=tour["slug"]).first()
        if experience is None:
            continue
        before = (bool(experience.image), bool(getattr(experience, "image_2", None)))
        if tour["image"] and not experience.image:
            _attach(experience, tour["image"])
        if tour.get("image_2") and not getattr(experience, "image_2", None):
            _attach(experience, tour["image_2"], "image_2")
        if (bool(experience.image), bool(getattr(experience, "image_2", None))) != before:
            experience.save()
            changed += 1
    return changed


def install_tours(Category, Experience, with_images: bool = True) -> int:
    """Inaweka tours 9 (zilizopo haziguswi). Inarudisha idadi ya zilizoongezwa au kuhamishwa."""
    safari = Category.objects.filter(slug="safari").first()
    tours, _ = Category.objects.get_or_create(
        slug=TOURS_CATEGORY["slug"],
        defaults={"name": TOURS_CATEGORY["name"], "headline": TOURS_CATEGORY["headline"],
                  "description": TOURS_CATEGORY["description"], "sort_order": 5})
    categories = {"safari": safari, "zanzibar-tours": tours}
    changed = 0
    for order, tour in enumerate(TOURS, start=1):
        category = categories[tour["cat"]]
        if category is None or Experience.objects.filter(category=category, slug=tour["slug"]).exists():
            continue
        fields = {key: tour[key] for key in TEXT_FIELDS}
        fields.update(price_from=Decimal(tour["price"]), currency="USD", sort_order=order)
        old = (Experience.objects.filter(category__slug="zanzibar-excursions", slug=tour["old"]).first()
               if tour.get("old") else None)
        if old is not None:
            # Inahamishwa: hadithi/ratiba/FAQ zinabaki; maandishi ya orodha ya mteja yanachukua nafasi
            # na tafsiri zake mpya zinajazwa na install_seed_translations.
            old.category = category
            for key, value in fields.items():
                setattr(old, key, value)
            old.translations = {code: {k: v for k, v in data.items() if k not in TEXT_FIELDS}
                                for code, data in (old.translations or {}).items()}
            experience = old
        else:
            experience = Experience(category=category, slug=tour["slug"], **fields)
        if with_images and tour["image"]:
            _attach(experience, tour["image"])
        if with_images and tour.get("image_2"):
            _attach(experience, tour["image_2"], "image_2")
        experience.save()
        changed += 1
    return changed
