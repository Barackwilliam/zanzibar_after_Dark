import re

from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models

from .images import optimize_image_fields

hex_color = RegexValidator(r"^#[0-9A-Fa-f]{6}$", "Tumia rangi ya hex, mfano #22C4F0.")

CONTENT_VERSION_KEY = "content-version"


def bump_content_version() -> None:
    """Inabatilisha cache ya kurasa za wageni baada ya badiliko lolote la maudhui."""
    SiteSettings.objects.filter(pk=1).update(content_version=models.F("content_version") + 1)
    cache.delete(CONTENT_VERSION_KEY)


class Theme(models.Model):
    LAYOUT_GRID = "grid"
    LAYOUT_LIST = "list"
    LAYOUT_CHOICES = [(LAYOUT_GRID, "Cards grid"), (LAYOUT_LIST, "Wide list")]

    name = models.CharField(max_length=60, unique=True)
    background = models.CharField(max_length=7, default="#070D1A", validators=[hex_color])
    surface = models.CharField(max_length=7, default="#0F1B31", validators=[hex_color])
    accent = models.CharField(max_length=7, default="#22C4F0", validators=[hex_color])
    accent_2 = models.CharField("Second accent", max_length=7, default="#3B82F6", validators=[hex_color])
    text = models.CharField(max_length=7, default="#E8F4FA", validators=[hex_color])
    muted = models.CharField(max_length=7, default="#8FA6BF", validators=[hex_color])
    layout = models.CharField(max_length=10, choices=LAYOUT_CHOICES, default=LAYOUT_GRID)
    show_glow = models.BooleanField("Neon glow effects", default=True)
    hero_image = models.ImageField(upload_to="themes/", blank=True)
    hero_image_small = models.ImageField(upload_to="themes/", blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        optimize_image_fields(self, "hero_image", "hero_image_small", small_aspect=(3, 5))  # wima kwa simu
        super().save(*args, **kwargs)
        bump_content_version()

    @property
    def accent_rgb(self) -> str:
        h = self.accent.lstrip("#")
        return ", ".join(str(int(h[i : i + 2], 16)) for i in (0, 2, 4))


class SiteSettings(models.Model):
    """Mpangilio mmoja wa mfumo mzima (singleton, pk=1)."""

    brand_name = models.CharField(max_length=80, default="Zanzibar After Dark")
    tagline = models.CharField(max_length=140, default="Your Zanzibar guest help center")
    intro = models.TextField(
        default="Tours, safaris, transfers and the best of Zanzibar, booked in one WhatsApp message.",
    )
    whatsapp_number = models.CharField(
        max_length=15,
        blank=True,
        help_text="International format without +, e.g. 255712345678.",
        validators=[RegexValidator(r"^\d{9,15}$", "Digits only, in international format (e.g. 2557...).")],
    )
    default_theme = models.ForeignKey(Theme, on_delete=models.PROTECT, null=True, blank=True, related_name="+")
    logo = models.ImageField(upload_to="brand/", blank=True)
    footer_note = models.CharField(max_length=200, blank=True, default="Trusted local experts in Zanzibar.")
    translations = models.JSONField(default=dict, blank=True)  # {"de": {"intro": ..., "footer_note": ...}}
    content_version = models.PositiveIntegerField(default=1, editable=False)

    class Meta:
        verbose_name = "Site settings"
        verbose_name_plural = "Site settings"

    def __str__(self):
        return "Site settings"

    def clean(self):
        if self.whatsapp_number:
            self.whatsapp_number = re.sub(r"\D", "", self.whatsapp_number)
        if self.pk and self.pk != 1:
            raise ValidationError("There is only one settings record.")

    def save(self, *args, **kwargs):
        if getattr(self, "_localized", None):  # tafsiri ya mgeni isiandike juu ya Kiingereza
            raise RuntimeError("Localized object must not be saved")
        self.pk = 1
        if self.logo and not getattr(self.logo, "_committed", True):
            optimize_image_fields(self, "logo")
        super().save(*args, **kwargs)
        bump_content_version()

    @classmethod
    def load(cls) -> "SiteSettings":
        obj, _ = cls.objects.select_related("default_theme").get_or_create(pk=1)
        return obj

    @classmethod
    def content_version_cached(cls) -> int:
        version = cache.get(CONTENT_VERSION_KEY)
        if version is None:
            version = cls.objects.filter(pk=1).values_list("content_version", flat=True).first() or 0
            cache.set(CONTENT_VERSION_KEY, version, 30)
        return version
