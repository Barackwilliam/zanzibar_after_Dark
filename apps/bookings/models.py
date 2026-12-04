from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.catalog.models import Category, Experience
from apps.hotels.models import Hotel

CURRENCIES = [("USD", "USD"), ("TZS", "TZS")]


class Booking(models.Model):
    """
    Booking iliyothibitishwa, inaingizwa na admin baada ya kukamilika WhatsApp.
    Asilimia ya gawio inanakiliwa wakati wa kuhifadhi ili ripoti za zamani zisibadilike
    hata kama asilimia ya hoteli ikibadilishwa baadaye.
    """

    STATUS_CONFIRMED = "confirmed"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [(STATUS_CONFIRMED, "Confirmed"), (STATUS_CANCELLED, "Cancelled")]

    hotel = models.ForeignKey(Hotel, on_delete=models.PROTECT, related_name="bookings")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    experience = models.ForeignKey(Experience, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    service_label = models.CharField("Service", max_length=200)
    guest_name = models.CharField(max_length=120, blank=True)
    guests = models.PositiveSmallIntegerField(default=1)
    service_date = models.DateField(default=timezone.localdate)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=3, choices=CURRENCIES, default="USD")
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, editable=False)
    commission_amount = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_CONFIRMED)
    notes = models.TextField(blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-service_date", "-id"]
        indexes = [models.Index(fields=["hotel", "service_date"], name="booking_hotel_date")]
        constraints = [models.CheckConstraint(condition=models.Q(amount__gte=0), name="booking_amount_non_negative")]

    def __str__(self):
        return f"{self.service_label} — {self.hotel}"

    def save(self, *args, **kwargs):
        if self.commission_rate is None or self._state.adding:
            self.commission_rate = self.hotel.commission_rate
        self.commission_amount = (self.amount * self.commission_rate / Decimal(100)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        super().save(*args, **kwargs)
