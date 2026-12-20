from datetime import date, timedelta
from urllib.parse import parse_qs, urlparse

from django.core.cache import cache
from django.test import TestCase

from apps.analytics.models import BookClick
from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.catalog.tours import install_tours
from apps.core.models import SiteSettings
from apps.guest.booking import parse_booking
from apps.hotels.models import Hotel


class BookingFormTests(TestCase):
    """Fomu ya booking (bila JS) -> uthibitisho wa server -> ujumbe wa kitaalamu wa WhatsApp."""

    def setUp(self):
        cache.clear()
        site = SiteSettings.load()
        site.whatsapp_number = "255700000000"
        site.save()
        Category.objects.create(name="Safari", slug="safari")
        install_tours(Category, Experience, with_images=False)
        self.hotel = Hotel.objects.create(name="Coral Bay")
        self.day = (date.today() + timedelta(days=7)).isoformat()

    def message(self, response):
        self.assertEqual(response.status_code, 302)
        return parse_qs(urlparse(response["Location"]).query)["text"][0]

    def test_tour_card_and_detail_open_the_form(self):
        token = self.hotel.qr_token
        form_url = f"/h/{token}/zanzibar-tours/mnemba-snorkeling/book/"
        self.assertContains(self.client.get(f"/h/{token}"), f'href="{form_url}"')
        self.assertContains(self.client.get(f"/h/{token}/zanzibar-tours/mnemba-snorkeling/"), f'href="{form_url}"')
        page = self.client.get(form_url)
        for text in ['name="nationality"', 'name="adults"', 'name="children"', 'name="date"', "Coral Bay",
                     'value="zanzibar-tours/mnemba-snorkeling" selected', f'action="/go/{token}/"']:
            self.assertContains(page, text)
        self.assertEqual(page["Cache-Control"], "private, max-age=0")  # prefetch ya browser inaruhusiwa
        self.assertContains(page, 'class="sheet"')
        self.assertNotContains(page, "speculationrules")
        self.assertContains(self.client.get(f"/h/{token}"), "speculationrules")
        self.assertEqual(self.client.get(form_url + "?err=name&name=x")["Cache-Control"], "private, no-store")

    def test_missing_required_fields_go_back_to_the_form_with_answers(self):
        r = self.client.get(f"/go/{self.hotel.qr_token}/", {"f": "1", "t": "zanzibar-tours/quad-bike", "adults": "3",
                                                            "notes": "hi"})
        self.assertEqual(r.status_code, 302)
        self.assertIn("/zanzibar-tours/quad-bike/book/", r["Location"])
        self.assertIn("err=date%2Cname%2Cnationality", r["Location"])
        self.assertFalse(BookClick.objects.exists())  # click inahesabiwa tu fomu ikikamilika
        page = self.client.get(r["Location"].split("#")[0])
        self.assertContains(page, "Please fill in the fields marked in red.")
        self.assertContains(page, '<option value="3" selected>')

    def test_professional_whatsapp_message_with_ref_and_estimate(self):
        r = self.client.get(f"/go/{self.hotel.qr_token}/", {
            "f": "1", "t": "zanzibar-tours/mnemba-snorkeling", "date": self.day, "adults": "2", "children": "1",
            "ages": "7", "name": "Anna *Smith*", "nationality": "DE", "phone": "+49 151", "email": "a@b.de",
            "room": "214", "pickup_time": "08:30", "dietary": "Vegetarian"}, HTTP_ACCEPT_LANGUAGE="de")
        text = self.message(r)
        for part in ["*NEW BOOKING REQUEST*", "*Mnemba Snorkeling + Dolphin*", "2 adults · 1 child (ages 7)",
                     "*Price:* $50 per person", "*Estimated total:* $100 (2 adults)", "price confirmed on WhatsApp",
                     "Name: Anna Smith", "Nationality: Germany", "Hotel: Coral Bay · Room 214",
                     "Preferred time: 08:30", "Dietary: Vegetarian", f"Ref: {self.hotel.ref_code}", "🌐 Deutsch"]:
            self.assertIn(part, text)
        self.assertEqual(BookClick.objects.get().experience.slug, "mnemba-snorkeling")

    def test_kite_uses_course_price_and_other_nationality(self):
        text = self.message(self.client.get("/go/direct/", {
            "f": "1", "t": "zanzibar-tours/kite-surfing-paje", "date": self.day, "adults": "1", "name": "Li",
            "nationality": "OTHER", "nationality_other": "Mongolia", "accommodation": "Paje Lodge"}))
        self.assertIn("$400 per 3-day course", text)
        self.assertIn("Nationality: Mongolia", text)
        self.assertIn("Hotel: Paje Lodge", text)
        self.assertIn("Ref: WEB", text)

    def test_package_message_uses_price_table(self):
        safari = Category.objects.get(slug="safari")
        level, _ = PriceLevel.objects.get_or_create(name="Middle")
        pkg = Experience.objects.create(category=safari, name="Classic Circuit", slug="classic", duration="5 days")
        Price.objects.create(experience=pkg, level=level, people=2, high=2390, low=1910)
        page = self.client.get("/h/direct/safari/classic/book/")
        self.assertContains(page, f'<option value="{level.pk}"')
        text = self.message(self.client.get("/go/direct/", {
            "f": "1", "t": "safari/classic", "date": self.day, "adults": "2", "level": str(level.pk),
            "name": "Marco", "nationality": "IT"}))
        self.assertIn("Level:* Middle", text)
        self.assertIn("$2,390 pp high season · $1,910 low season", text)
        self.assertIn("$4,780 (2 guests, high season)", text)

    def test_parse_booking_rejects_bad_values(self):
        data, errors = parse_booking({"date": "2001-01-01", "adults": "99", "name": " ", "nationality": "XX",
                                      "email": "nope", "pickup_time": "8am"})
        self.assertEqual(sorted(errors), ["adults", "date", "name", "nationality"])
        self.assertEqual((data["email"], data["pickup_time"]), ("", ""))
