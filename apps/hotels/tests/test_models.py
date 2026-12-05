from decimal import Decimal
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from PIL import Image

from apps.bookings.models import Booking
from apps.catalog.models import Category
from apps.core.models import SiteSettings
from apps.hotels.models import TOKEN_ALPHABET, Hotel


def jpeg_upload(width=2400, height=1600, name="photo.jpg"):
    buffer = BytesIO()
    Image.new("RGB", (width, height), (10, 120, 200)).save(buffer, "JPEG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/jpeg")


class HotelTests(TestCase):
    def test_new_hotels_get_permanent_unique_codes(self):
        a = Hotel.objects.create(name="Kendwa Rocks")
        b = Hotel.objects.create(name="Kendwa Rocks")
        self.assertEqual((a.ref_code, b.ref_code), ("ZAD-H001", "ZAD-H002"))
        self.assertEqual((a.slug, b.slug), ("kendwa-rocks", "kendwa-rocks-2"))
        self.assertNotEqual(a.qr_token, b.qr_token)
        self.assertEqual(len(a.qr_token), 8)
        self.assertTrue(set(a.qr_token) <= set(TOKEN_ALPHABET))

    def test_codes_never_change_on_edit(self):
        hotel = Hotel.objects.create(name="Old Name")
        token, ref = hotel.qr_token, hotel.ref_code
        hotel.name = "New Name"
        hotel.save()
        hotel.refresh_from_db()
        self.assertEqual((hotel.qr_token, hotel.ref_code), (token, ref))

    def test_ref_code_continues_after_deletion(self):
        Hotel.objects.create(name="A")
        b = Hotel.objects.create(name="B")
        Hotel.objects.create(name="C").delete()
        self.assertEqual(Hotel.objects.create(name="D").ref_code, "ZAD-H003")
        self.assertEqual(b.ref_code, "ZAD-H002")


class BookingCommissionTests(TestCase):
    def test_commission_is_snapshotted(self):
        hotel = Hotel.objects.create(name="Sea Cliff", commission_rate=Decimal("12.50"))
        booking = Booking.objects.create(hotel=hotel, service_label="Safari Blue", amount=Decimal("199.99"))
        self.assertEqual(booking.commission_rate, Decimal("12.50"))
        self.assertEqual(booking.commission_amount, Decimal("25.00"))

        hotel.commission_rate = Decimal("20")
        hotel.save()
        booking.amount = Decimal("100")
        booking.save()
        booking.refresh_from_db()
        self.assertEqual(booking.commission_rate, Decimal("12.50"))
        self.assertEqual(booking.commission_amount, Decimal("12.50"))


class ContentVersionAndImageTests(TestCase):
    def test_content_change_bumps_version_and_images_become_webp(self):
        SiteSettings.load()
        before = SiteSettings.objects.get(pk=1).content_version
        category = Category.objects.create(name="Safari", image=jpeg_upload())
        self.assertGreater(SiteSettings.objects.get(pk=1).content_version, before)

        self.assertTrue(category.image.name.endswith(".webp"))
        self.assertTrue(category.image_small.name.endswith("-sm.webp"))
        with Image.open(category.image.path) as large, Image.open(category.image_small.path) as small:
            self.assertEqual((large.format, large.width, large.height), ("WEBP", 1600, 1067))
            self.assertEqual((small.width, small.height), (720, 900))  # wima 4:5 kwa kadi
        category.image.delete(save=False)
        category.image_small.delete(save=False)
