from django.db import models
from django.db.models import Q

from apps.catalog.models import Category, Experience
from apps.hotels.models import Hotel


class EventBase(models.Model):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    # sha256(siri + tarehe + IP + user agent): inatambua mgeni yule yule ndani ya siku
    # moja bila kuhifadhi IP yake (faragha).
    visitor_hash = models.CharField(max_length=64)
    device = models.CharField(max_length=10, blank=True)  # mobile / tablet / desktop
    is_bot = models.BooleanField(default=False)

    class Meta:
        abstract = True


class ScanEvent(EventBase):
    """Kila mara page ya hoteli inafunguliwa (kwa kuscan QR au link yake)."""

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, related_name="scans")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["hotel", "created_at"], name="scan_hotel_time_human",
                         condition=Q(is_bot=False)),
        ]


class BookClick(EventBase):
    """Kila mara mgeni anabonyeza Book (kabla ya kwenda WhatsApp)."""

    hotel = models.ForeignKey(Hotel, on_delete=models.CASCADE, null=True, blank=True, related_name="book_clicks")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name="+")
    experience = models.ForeignKey(Experience, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    label = models.CharField(max_length=200)  # jina la huduma wakati wa click (historia)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["hotel", "created_at"], name="click_hotel_time_human",
                         condition=Q(is_bot=False)),
        ]
