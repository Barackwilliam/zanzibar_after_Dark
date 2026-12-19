from decimal import Decimal

from django.core.cache import cache
from django.test import TestCase

from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.catalog.tours import TOURS, install_tours
from apps.core.models import SiteSettings


class TopToursTests(TestCase):
    """Tours 9 za mteja: juu ya ukurasa wa QR, mpangilio wake, rangi za safari/beach, bei juu bila upau unaoelea."""

    def setUp(self):
        cache.clear()
        site = SiteSettings.load()
        site.whatsapp_number = "255700000000"
        site.save()
        self.safari = Category.objects.create(name="Safari", slug="safari")
        self.excursions = Category.objects.create(name="Zanzibar Excursions", slug="zanzibar-excursions")
        self.blue = Experience.objects.create(category=self.excursions, name="Safari Blue Paradise",
                                              slug="safari-blue-paradise", story="Menai Bay story", sort_order=4)
        Experience.objects.create(category=self.excursions, name="Spice Farm", slug="spice-island-secrets")
        install_tours(Category, Experience, with_images=False)

    def test_install_moves_safari_blue_and_keeps_its_story(self):
        self.blue.refresh_from_db()
        self.assertEqual(self.blue.category.slug, "zanzibar-tours")
        self.assertEqual(self.blue.name, "Safari Blue")
        self.assertEqual(self.blue.price_from, Decimal("110"))
        self.assertEqual(self.blue.story, "Menai Bay story")
        self.assertEqual(Experience.objects.filter(slug="safari-blue-paradise").count(), 1)
        # mara ya pili haiongezi wala kubadilisha kitu
        self.assertEqual(install_tours(Category, Experience, with_images=False), 0)

    def test_tours_on_top_in_client_order_and_not_repeated(self):
        html = self.client.get("/").content.decode()
        names = [t["name"] for t in TOURS]
        positions = [html.index(f">{name}</a></h3>") for name in names]
        self.assertEqual(positions, sorted(positions))
        self.assertLess(html.index('id="tours"'), html.index("Spice Farm"))
        self.assertEqual(html.count(">Safari Blue</a></h3>"), 1)
        self.assertEqual(html.count('class="tour safari"'), 1)  # Mikumi = beige
        self.assertIn("Pickup: Nungwi &amp; Kendwa", html)
        self.assertIn("per 3-day course", html)  # Kite si "per person"
        self.assertIn("Book on WhatsApp", html)

    def test_detail_has_price_box_and_no_floating_bar(self):
        html = self.client.get("/h/direct/zanzibar-tours/kite-surfing-paje/").content.decode()
        self.assertIn('class="pbox"', html)
        self.assertIn("$400", html)
        self.assertIn("per 3-day course", html)
        self.assertIn("Pickup: On request", html)
        self.assertNotIn('class="bar"', html)
        self.assertIn('<div class="light">', html)
        self.assertIn('href="/h/direct#tours"', html)
        mikumi = self.client.get("/h/direct/safari/mikumi-safari/").content.decode()
        self.assertIn('<div class="light safari">', mikumi)

    def test_package_with_price_table_is_not_a_tour(self):
        level, _ = PriceLevel.objects.get_or_create(name="Budget")
        pkg = Experience.objects.create(category=self.safari, name="Classic Circuit", slug="classic", price_from=Decimal("900"))
        Price.objects.create(experience=pkg, level=level, people=2, high=Decimal("1000"))
        html = self.client.get("/").content.decode()
        self.assertNotIn(">Classic Circuit</a></h3>", html[html.index('id="tours"'):html.index("</section>", html.index('id="tours"'))])
