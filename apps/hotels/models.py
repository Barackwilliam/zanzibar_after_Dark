import secrets
from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import IntegrityError, models, transaction
from django.urls import reverse
from django.utils.text import slugify

from apps.core.models import Theme, bump_content_version

# Herufi zisizochanganya (hakuna 0/O, 1/l/I) kwa token ya QR.
TOKEN_ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"
TOKEN_LENGTH = 8


def new_qr_token() -> str:
    return "".join(secrets.choice(TOKEN_ALPHABET) for _ in range(TOKEN_LENGTH))


class Hotel(models.Model):
    """
    Hoteli mbia. `qr_token` na `ref_code` HAZIBADILIKI kamwe baada ya kutengenezwa:
    QR iliyochapishwa inaelekeza kwenye /h/<qr_token>, na ref_code inaenda kwenye
    kila ujumbe wa WhatsApp ili booking ijulikane imetoka hoteli gani.
    """

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    area = models.CharField("Area / location", max_length=120, blank=True)
    qr_token = models.CharField(max_length=16, unique=True, editable=False)
    ref_code = models.CharField(max_length=16, unique=True, editable=False)
    commission_rate = models.DecimalField(
        "Commission %",
        max_digits=5,
        decimal_places=2,
        default=Decimal("10.00"),
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Share of each confirmed booking paid to this hotel.",
    )
    contact_name = models.CharField(max_length=120, blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    welcome_message = models.CharField(
        max_length=200, blank=True, help_text="Optional. Replaces the welcome line at the top of this hotel's page."
    )
    theme = models.ForeignKey(
        Theme, on_delete=models.SET_NULL, null=True, blank=True, related_name="hotels",
        help_text="Leave empty to use the default theme.",
    )
    is_active = models.BooleanField(
        default=True, help_text="When off, the QR code still opens the guest page, but scans are no longer credited to this hotel."
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("guest:hotel", args=[self.qr_token])

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:120] or "hotel"
            slug, n = base, 2
            while Hotel.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f"{base}-{n}", n + 1
            self.slug = slug
        if self.pk:
            return super().save(*args, **kwargs)
        # Hoteli mpya: tengeneza token na ref_code, jaribu tena kama zimegongana.
        for _ in range(5):
            self.qr_token = new_qr_token()
            self.ref_code = self._next_ref_code()
            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)
            except IntegrityError:
                if Hotel.objects.filter(slug=self.slug).exists():
                    raise
        raise IntegrityError("Imeshindwa kutengeneza code ya kipekee ya hoteli.")

    @staticmethod
    def _next_ref_code() -> str:
        last = Hotel.objects.order_by("-id").values_list("ref_code", flat=True).first()
        number = int(last.rsplit("H", 1)[1]) + 1 if last else 1
        return f"ZAD-H{number:03d}"


def _bump(sender, **kwargs):
    bump_content_version()


models.signals.post_delete.connect(_bump, sender=Hotel, dispatch_uid="hotel-delete-bump")
