"""
Inaweka maudhui ya mwanzo: theme, mpangilio, huduma 8 za mteja na hoteli za mfano.
Ni salama kuiendesha mara nyingi (haiandiki juu ya maudhui yaliyopo).

    python manage.py seed_demo --whatsapp 2557XXXXXXXX
"""

import os
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils.text import slugify

from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.catalog.packages import SAFARI_CATEGORY, install_packages
from apps.catalog.tours import install_tours
from apps.catalog.translation import install_seed_translations
from apps.core.models import SiteSettings, Theme
from apps.guest.stories import editorial_fields
from apps.hotels.models import Hotel

IMAGES = Path(__file__).resolve().parents[2] / "demo_images"
CREDIT = "Photo: Unsplash (placeholder)"
# Picha halisi za mteja (zinachukua nafasi ya placeholder za Unsplash).
CLIENT_PHOTOS = {
    "hero", "safari-blue-paradise", "stone-town-time-travel", "zanzibar-excursions",
    "prison-island-escape", "sandbank-heaven", "jozani-monkey-forest", "dolphin-adventure",
    "sunset-cruise-magic", "place-to-eat",
}
CLIENT_CREDIT = "Photo: Zanzibar After Dark"

CATEGORIES = [
    {
        "name": "Zanzibar Excursions",
        "headline": "Unforgettable Island Adventures",
        "description": "Discover the best of Zanzibar in one day.",
        "experiences": [
            ("Dolphin Adventure", "Swim alongside wild dolphins in the turquoise waters off Kizimkazi.", "Half day"),
            ("Prison Island Escape", "Meet the giant Aldabra tortoises and snorkel the reef around historic Changuu.", "Half day"),
            ("Safari Blue Paradise", "Sail by dhow, snorkel coral gardens and feast on fresh seafood on a sandbank.", "Full day"),
            ("Spice Island Secrets", "Touch, smell and taste the cloves, cinnamon and vanilla that made Zanzibar famous.", "Half day"),
            ("Stone Town Time Travel", "Wander the alleys, carved doors and palaces of a UNESCO World Heritage town.", "3 hours"),
            ("Sunset Cruise Magic", "Watch the sky turn gold from a traditional dhow as the sun sets over the ocean.", "2 hours"),
            ("Jozani Monkey Forest", "Walk among the rare red colobus monkeys found only in Zanzibar.", "Half day"),
            ("Sandbank Heaven", "Your own strip of white sand in the middle of the Indian Ocean.", "Half day"),
        ],
    },
    {
        "name": "Safari",
        "headline": SAFARI_CATEGORY["headline"],
        "description": SAFARI_CATEGORY["description"],
    },
    {
        "name": "Mountain Climbing",
        "description": "Climb Mount Kilimanjaro and Mount Meru with experienced guides. "
        "All equipment, food, and park fees arranged for you.",
    },
    {
        "name": "Bus Tickets",
        "description": "Travel to Dar es Salaam, Arusha, and Moshi easily. "
        "We book your bus ticket and deliver it to your hotel room.",
    },
    {
        "name": "Culture Tourism",
        "description": "Explore Stone Town, Spice Farms, and Jozani Forest. "
        "Learn the real history and culture of Zanzibar with a local guide.",
    },
    {
        "name": "Transfers",
        "description": "Safe and fast transfer from Airport or Ferry Port to your hotel. "
        "Our driver will be waiting for you when you arrive.",
    },
    {
        "name": "Place to Eat",
        "description": "We help you find the best restaurants in Zanzibar. "
        "Local food, seafood, and international food near your hotel.",
    },
    {
        "name": "Curio Shops",
        "description": "Buy real Tanzanian gifts, paintings, wood carvings, and spices. "
        "We bring samples to your room and you choose what you like.",
    },
]

DEMO_HOTELS = [
    ("Demo Beach Resort", "Nungwi"),
    ("Demo Stone Town Inn", "Stone Town"),
    ("Demo Paje Lodge", "Paje"),
]


def _attach(instance, field: str, slug: str) -> None:
    path = IMAGES / f"{slug}.webp"
    if path.exists() and not getattr(instance, field):
        # Haijahifadhiwa bado: model.save() itaibadilisha na kutengeneza toleo dogo.
        setattr(instance, field, ContentFile(path.read_bytes(), name=path.name))


class Command(BaseCommand):
    help = "Weka maudhui ya mwanzo (theme, huduma 8, hoteli za mfano)."

    def add_arguments(self, parser):
        parser.add_argument("--whatsapp", default=os.environ.get("WHATSAPP_NUMBER", ""),
                            help="Namba ya WhatsApp kwa mfumo wa kimataifa, mfano 2557XXXXXXXX.")
        parser.add_argument("--no-hotels", action="store_true", help="Usitengeneze hoteli za mfano.")
        parser.add_argument("--once", action="store_true",
                            help="Ruka kama huduma zipo tayari (kwa build ya kila deploy).")

    @transaction.atomic
    def handle(self, *args, whatsapp, no_hotels, once=False, **options):
        if once and Category.objects.exists():
            # Mteja akishabadilisha/futa huduma, deploy isizirudishe.
            self.stdout.write("Maudhui yapo tayari: seed imerukwa.")
            return
        theme, created = Theme.objects.get_or_create(
            name="After Dark",
            defaults={"background": "#060C1D", "surface": "#0D1830", "accent": "#1CC8F0",
                      "accent_2": "#E9B872", "text": "#EAF6FB", "muted": "#93A9C2"},
        )
        if not theme.hero_image:
            _attach(theme, "hero_image", "hero")
            theme.save()

        site = SiteSettings.load()
        if not site.default_theme_id:
            site.default_theme = theme
        if whatsapp and not site.whatsapp_number:
            site.whatsapp_number = "".join(ch for ch in whatsapp if ch.isdigit())
        if site.tagline == SiteSettings._meta.get_field("tagline").default:
            site.tagline = "Discover Zanzibar | & beyond"
        site.save()

        for order, data in enumerate(CATEGORIES, start=1):
            category, _ = Category.objects.get_or_create(
                name=data["name"],
                defaults={"headline": data.get("headline", ""), "description": data["description"],
                          "sort_order": order * 10, "image_credit": CREDIT,
                          **editorial_fields(slugify(data["name"]))},
            )
            if not category.image:
                _attach(category, "image", category.slug)
                if category.slug in CLIENT_PHOTOS:
                    category.image_credit = CLIENT_CREDIT
                category.save()
            for xp_order, (name, summary, duration) in enumerate(data.get("experiences", []), start=1):
                experience, _ = Experience.objects.get_or_create(
                    category=category, name=name,
                    defaults={"summary": summary, "duration": duration, "sort_order": xp_order * 10,
                              "image_credit": CREDIT, **editorial_fields(slugify(name))},
                )
                if not experience.image:
                    _attach(experience, "image", experience.slug)
                    if experience.slug in CLIENT_PHOTOS:
                        experience.image_credit = CLIENT_CREDIT
                    experience.save()

        safari = Category.objects.filter(slug="safari").first()
        if safari:
            install_packages(safari, Experience, PriceLevel, Price)
        install_seed_translations(Category, Experience, PriceLevel, SiteSettings)
        if install_tours(Category, Experience):  # tours 9 za juu (Safari Blue/Sunset zinahamishwa kutoka Excursions)
            install_seed_translations(Category, Experience, PriceLevel, SiteSettings)

        if not no_hotels:
            for name, area in DEMO_HOTELS:
                Hotel.objects.get_or_create(name=name, defaults={"area": area})

        self.stdout.write(self.style.SUCCESS("Maudhui ya mwanzo yamewekwa."))
        if not site.whatsapp_number:
            self.stdout.write(self.style.WARNING("Namba ya WhatsApp bado haijawekwa (tumia --whatsapp)."))
        for hotel in Hotel.objects.all():
            self.stdout.write(f"  {hotel.ref_code}  /h/{hotel.qr_token}  {hotel.name}")
