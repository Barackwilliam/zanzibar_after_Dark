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
    duration = models.CharField(max_length=40, blank=True, help_text="Example: Full day, 3 hours")
    price_from = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, default="USD", choices=[("USD", "USD"), ("TZS", "TZS")])
    image = models.ImageField(upload_to="experiences/", blank=True)
    image_small = models.ImageField(upload_to="experiences/", blank=True, editable=False)
    image_credit = models.CharField(max_length=160, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["sort_order", "name"]
        constraints = [models.UniqueConstraint(fields=["category", "slug"], name="experience_unique_slug_per_category")]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:110]
        optimize_image_fields(self, "image", "image_small")
        super().save(*args, **kwargs)
        bump_content_version()


def _bump(sender, **kwargs):
    bump_content_version()


models.signals.post_delete.connect(_bump, sender=Category, dispatch_uid="category-delete-bump")
models.signals.post_delete.connect(_bump, sender=Experience, dispatch_uid="experience-delete-bump")
