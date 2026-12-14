from urllib.parse import unquote

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, override_settings

from apps.analytics.models import ScanEvent
from apps.catalog.models import Category, Experience, PriceLevel
from apps.catalog.translation import _seed, install_seed_translations, localize
from apps.core.models import SiteSettings
from apps.guest.content import whatsapp_message
from apps.hotels.models import Hotel

PHONE_UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148 Safari/604.1"


@override_settings(DEBUG=False)
class LanguageTests(TestCase):
    def setUp(self):
        cache.clear()
        site = SiteSettings.load()
        site.whatsapp_number = "255700000000"
        site.save()
        self.hotel = Hotel.objects.create(name="Coral Bay")
        self.cat = Category.objects.create(name="Transfers",
                                           translations={"de": {"name": "Transfers DE"}, "ru": {"name": "Трансферы"}})
        self.exp = Experience.objects.create(category=self.cat, name="Airport pick-up",
                                             translations={"de": {"name": "Abholung vom Flughafen"}})

    def get(self, url, **extra):
        return self.client.get(url, HTTP_USER_AGENT=PHONE_UA, **extra)

    def test_english_is_the_default(self):
        response = self.get("/")
        self.assertEqual(response["Content-Language"], "en")
        self.assertContains(response, '<html lang="en"')
        self.assertContains(response, "Airport pick-up")

    def test_phone_language_is_detected(self):
        response = self.get("/", HTTP_ACCEPT_LANGUAGE="de-DE,de;q=0.9,en;q=0.5")
        self.assertEqual(response["Content-Language"], "de")
        self.assertContains(response, "Abholung vom Flughafen")
        self.assertContains(response, "Willkommen bei")
        self.assertIn("Accept-Language", response["Vary"])

    def test_unknown_language_falls_back_to_english(self):
        response = self.get("/", HTTP_ACCEPT_LANGUAGE="sw-TZ,sw;q=0.9")
        self.assertEqual(response["Content-Language"], "en")

    def test_switcher_sets_a_cookie_that_wins_over_the_phone(self):
        response = self.get("/?lang=ru", HTTP_ACCEPT_LANGUAGE="de")
        self.assertEqual(response.cookies["zad_lang"].value, "ru")
        self.assertContains(response, "Трансферы")
        response = self.get("/", HTTP_ACCEPT_LANGUAGE="de")
        self.assertEqual(response["Content-Language"], "ru")

    def test_missing_translation_shows_english(self):
        response = self.get("/?lang=fr")
        self.assertEqual(response["Content-Language"], "fr")
        self.assertContains(response, "Airport pick-up")

    def test_cache_is_kept_per_language(self):
        self.get("/?lang=de")
        self.assertContains(self.get("/?lang=en"), "Airport pick-up")
        self.assertContains(self.get("/?lang=de"), "Abholung vom Flughafen")

    def test_switching_language_on_a_hotel_page_is_not_a_new_scan(self):
        self.get(f"/h/{self.hotel.qr_token}")
        self.get(f"/h/{self.hotel.qr_token}?lang=it")
        self.assertEqual(ScanEvent.objects.count(), 1)

    def test_detail_and_route_pages_follow_the_language(self):
        url = f"/h/{self.hotel.qr_token}/{self.cat.slug}/{self.exp.slug}/?lang=de"
        self.assertContains(self.get(url), "Abholung vom Flughafen")

    def test_whatsapp_message_stays_english_and_names_the_language(self):
        site = SiteSettings.load()
        text = whatsapp_message(site, self.hotel, self.cat, self.exp, lang="de")
        self.assertIn("Airport pick-up", text)
        self.assertIn("🌐 Language: Deutsch", text)
        self.assertNotIn("Language:", whatsapp_message(site, self.hotel, self.cat, self.exp))
        response = self.get(f"/go/{self.hotel.qr_token}/{self.cat.slug}/{self.exp.slug}/?lang=de")
        self.assertIn("Language: Deutsch", unquote(response["Location"]))

    def test_localized_objects_are_never_saved(self):
        cat = localize(Category.objects.get(pk=self.cat.pk), "de")
        with self.assertRaises(RuntimeError):
            cat.save()


class SeedTranslationTests(TestCase):
    def test_seed_fills_only_untouched_english(self):
        en = _seed("en")["category"]["transfers"]
        cat = Category.objects.create(name=en["name"], description="Our own words", tagline=en["tagline"],
                                      translations={"it": {"tagline": "Scritto dal cliente"}})
        install_seed_translations(Category, Experience, PriceLevel, SiteSettings)
        cat.refresh_from_db()
        self.assertEqual(cat.translations["de"]["tagline"], _seed("de")["category"]["transfers"]["tagline"])
        self.assertNotIn("description", cat.translations["de"])  # mteja alibadilisha Kiingereza
        self.assertEqual(cat.translations["it"]["tagline"], "Scritto dal cliente")

    def test_seed_files_match_the_english_source(self):
        en = _seed("en")
        for code in ("de", "it", "fr", "es", "ru"):
            data = _seed(code)
            for kind in ("category", "experience", "pricelevel"):
                self.assertEqual(set(data[kind]), set(en[kind]), (code, kind))


class PortalTranslationTests(TestCase):
    def setUp(self):
        cache.clear()
        self.client.force_login(User.objects.create_user("boss", password="x", is_staff=True))
        self.cat = Category.objects.create(name="Transfers", translations={"ru": {"name": "Трансферы"}})

    def test_category_form_saves_translations(self):
        url = f"/portal/services/categories/{self.cat.pk}/"
        page = self.client.get(url)
        self.assertContains(page, "Translations")
        self.assertContains(page, "Трансферы")
        data = {"name": "Transfers", "currency": "USD", "sort_order": 0, "is_active": "on",
                "tr_de_name": "Transfers DE", "tr_de_tagline": "  Wir holen Sie ab  ", "tr_ru_name": ""}
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["form"].errors)
        self.cat.refresh_from_db()
        self.assertEqual(self.cat.translations, {"de": {"name": "Transfers DE", "tagline": "Wir holen Sie ab"}})
