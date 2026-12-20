from django.db import models
from django.utils.text import slugify

from apps.core.images import optimize_image_fields
from apps.core.models import bump_content_version


class DetailPage(models.Model):
    """Maelezo ya ukurasa wa huduma kwa mgeni. Mteja anayahariri kwenye portal (maandishi rahisi, kitu kimoja kwa mstari)."""

    tagline = models.CharField("Tagline", max_length=160, blank=True,
                               help_text="Short line under the title. Example: A full day of dhows, coral gardens and seafood.")
    story = models.TextField("Story", blank=True, help_text="The main text of the page. Leave an empty line between paragraphs.")
    highlights = models.TextField("Highlights", blank=True, help_text="One highlight per line.")
    itinerary = models.TextField("Day plan", blank=True,
                                 help_text="One step per line: <b>When | What happens</b>. Example: Morning | Pick-up from your hotel.")
    included = models.TextField("Usually included", blank=True, help_text="One item per line.")
    bring = models.TextField("What to bring", blank=True, help_text="One item per line.")
    facts = models.TextField("Quick facts", blank=True,
                             help_text="One fact per line: <b>Label | Value</b>. Example: Duration | Full day.")
    faq = models.TextField("Questions (FAQ)", blank=True,
                           help_text="One question per line: <b>Question | Answer</b>. "
                           "\"How do I book?\" and \"When do I pay?\" are always added.")
    # Tafsiri za mgeni: {"de": {"name": "...", "story": "..."}, "fr": {...}}. Sehemu tupu = Kiingereza kinaonyeshwa.
    translations = models.JSONField(default=dict, blank=True)

    class Meta:
        abstract = True


class Category(DetailPage):
    """Kundi la huduma (mfano Safari). Kama halina experiences, kundi lenyewe linabookiwa."""

    name = models.CharField(max_length=80)
    slug = models.SlugField(max_length=90, unique=True)
    headline = models.CharField(max_length=120, blank=True, help_text="Example: Unforgettable Island Adventures")
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to="categories/", blank=True)
    image_small = models.ImageField(upload_to="categories/", blank=True, editable=False)
    image_credit = models.CharField(max_length=160, blank=True)
    price_from = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD", choices=[("USD", "USD"), ("TZS", "TZS")])
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if getattr(self, "_localized", None):  # tafsiri ya mgeni isiandike juu ya Kiingereza
            raise RuntimeError("Localized object must not be saved")
        if not self.slug:
            self.slug = slugify(self.name)[:90]
        optimize_image_fields(self, "image", "image_small")
        super().save(*args, **kwargs)
        bump_content_version()


class Experience(DetailPage):
    """Huduma moja ndani ya kundi (mfano Safari Blue Paradise ndani ya Excursions)."""

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="experiences")
    name = models.CharField(max_length=100)
    slug = models.SlugField(max_length=110)
    summary = models.CharField(max_length=200, blank=True)
    badge = models.CharField(max_length=30, blank=True, help_text="Optional label on the card, e.g. Best seller.")
    duration = models.CharField(max_length=40, blank=True, help_text="Example: Full day, 3 hours")
    route = models.TextField(
        blank=True,
        help_text="Route for the live map: one line per day, places separated by >. "
                  "Example: Arusha > Tarangire > Karatu. A day with one place (Serengeti) is a full day there. "
                  "Known places: Arusha, Tarangire, Karatu, Ngorongoro, Serengeti, Maasai village, Manyara, Mto wa Mbu.")
    price_from = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD", choices=[("USD", "USD"), ("TZS", "TZS")])
    image = models.ImageField(upload_to="experiences/", blank=True)
    image_small = models.ImageField(upload_to="experiences/", blank=True, editable=False)
    image_credit = models.CharField(max_length=160, blank=True)
    image_2 = models.ImageField("Second photo", upload_to="experiences/", blank=True,
                                help_text="Optional. Shown next to the main photo on the tour card.")
    image_2_small = models.ImageField(upload_to="experiences/", blank=True, editable=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=["category", "slug"], name="experience_unique_slug_per_category")]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if getattr(self, "_localized", None):  # tafsiri ya mgeni isiandike juu ya Kiingereza
            raise RuntimeError("Localized object must not be saved")
        if not self.slug:
            self.slug = slugify(self.name)[:110]
        optimize_image_fields(self, "image", "image_small")
        optimize_image_fields(self, "image_2", "image_2_small")
        if not self.image_2:
            self.image_2_small = ""
        super().save(*args, **kwargs)
        bump_content_version()


class PriceLevel(models.Model):
    """Ngazi ya malazi ya package (mfano Budget, Middle, Luxury). Bei za kila package zinapangwa kwa ngazi."""

    name = models.CharField(max_length=60, unique=True)
    lodge = models.CharField("Lodge type", max_length=80, blank=True, help_text="Example: Comfort lodge")
    description = models.CharField(max_length=160, blank=True, help_text="Example: Real safari, best value")
    translations = models.JSONField(default=dict, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if getattr(self, "_localized", None):  # tafsiri ya mgeni isiandike juu ya Kiingereza
            raise RuntimeError("Localized object must not be saved")
        super().save(*args, **kwargs)
        bump_content_version()


class Price(models.Model):
    """Bei kwa mtu mmoja ya package: kwa ngazi, idadi ya watu na msimu (high / low)."""

    experience = models.ForeignKey(Experience, on_delete=models.CASCADE, related_name="prices")
    level = models.ForeignKey(PriceLevel, on_delete=models.CASCADE, related_name="prices")
    people = models.PositiveSmallIntegerField(help_text="Group size this price is for.")
    high = models.DecimalField("High season", max_digits=10, decimal_places=2)
    low = models.DecimalField("Low season", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["people", "level__sort_order"]
        constraints = [models.UniqueConstraint(fields=["experience", "level", "people"], name="price_unique_per_group")]

    def __str__(self):
        return f"{self.experience} · {self.level} · {self.people} pax"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        bump_content_version()


def _bump(sender, **kwargs):
    bump_content_version()


models.signals.post_delete.connect(_bump, sender=Category, dispatch_uid="category-delete-bump")
models.signals.post_delete.connect(_bump, sender=Experience, dispatch_uid="experience-delete-bump")
models.signals.post_delete.connect(_bump, sender=PriceLevel, dispatch_uid="level-delete-bump")
models.signals.post_delete.connect(_bump, sender=Price, dispatch_uid="price-delete-bump")
