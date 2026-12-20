from django import forms

from apps.bookings.models import Booking
from apps.catalog.models import Category, Experience, Price, PriceLevel
from apps.catalog.translation import FIELDS as TR_FIELDS, LANGS
from apps.core.models import SiteSettings, Theme
from apps.hotels.models import Hotel


class ColorInput(forms.TextInput):
    input_type = "color"


class HotelForm(forms.ModelForm):
    class Meta:
        model = Hotel
        fields = ["name", "area", "commission_rate", "contact_name", "contact_phone",
                  "welcome_message", "theme", "is_active", "notes"]
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}


class TranslationFormMixin:
    """Sehemu za lugha (de/it/fr/es/ru) kwa fields za maandishi; zinahifadhiwa kwenye `translations` (JSON).

    Kisanduku kitupu = mgeni anaona Kiingereza kwa sehemu hiyo.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        model = self._meta.model
        data = getattr(self.instance, "translations", None) or {}
        self.tr_names = [f for f in TR_FIELDS[model._meta.model_name] if f in self.fields]
        for code, _name in LANGS:
            for name in self.tr_names:
                source = self.fields[name]
                long = isinstance(source.widget, forms.Textarea)
                rows = source.widget.attrs.get("rows", 3) if long else None
                field = forms.CharField(
                    label=source.label, required=False,
                    widget=(forms.Textarea(attrs={"rows": rows}) if long else
                            forms.TextInput(attrs={"placeholder": str(getattr(self.instance, name, "") or "")[:120]})),
                    initial=(data.get(code) or {}).get(name, ""))
                field.lang = code
                self.fields[f"tr_{code}_{name}"] = field

    def translation_groups(self):
        groups = []
        for code, name in LANGS:
            fields = [self[f"tr_{code}_{f}"] for f in self.tr_names]
            done = sum(1 for b in fields if (b.value() or "").strip())
            groups.append({"code": code, "name": name, "fields": fields, "done": done, "total": len(fields)})
        return groups

    def save(self, commit=True):
        data = dict(self.instance.translations or {})
        for code, _name in LANGS:
            values = {f: (self.cleaned_data.get(f"tr_{code}_{f}") or "").strip() for f in self.tr_names}
            values = {k: v.replace("\r\n", "\n") for k, v in values.items() if v}
            if values:
                data[code] = values
            else:
                data.pop(code, None)
        self.instance.translations = data
        return super().save(commit)


DETAIL_FIELDS = ["tagline", "story", "itinerary", "included", "bring", "facts", "faq"]
DETAIL_WIDGETS = {"story": forms.Textarea(attrs={"rows": 7}),
                  **{f: forms.Textarea(attrs={"rows": 5}) for f in DETAIL_FIELDS[2:]}}


class DetailPageFormMixin:
    """Fields za ukurasa wa huduma zinakaa chini ya kichwa chake kwenye fomu."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tagline"].section = "Guest detail page"
        self.fields["tagline"].section_help = ("What guests see when they open this service. "
                                               "Empty sections are hidden from the page.")


class CategoryForm(TranslationFormMixin, DetailPageFormMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "headline", "description", "image", "image_credit", "price_from", "currency",
                  "sort_order", "is_active", *DETAIL_FIELDS]
        widgets = {"description": forms.Textarea(attrs={"rows": 4}), **DETAIL_WIDGETS}
        help_texts = {"sort_order": "Lower numbers appear first.",
                      "price_from": "Optional. Leave empty to hide the price."}


class ExperienceForm(TranslationFormMixin, DetailPageFormMixin, forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["route"].section = "Live route map"
        self.fields["route"].section_help = "Shown as an animated map on the guest page. Leave empty to hide the map."

    class Meta:
        model = Experience
        fields = ["category", "name", "summary", "badge", "duration", "price_from", "currency", "image", "image_2", "image_credit",
                  "sort_order", "is_active", *DETAIL_FIELDS, "route"]
        widgets = {**DETAIL_WIDGETS, "route": forms.Textarea(attrs={"rows": 5})}
        help_texts = {"sort_order": "Lower numbers appear first.",
                      "price_from": "Optional. Leave empty to hide the price."}


class PriceLevelForm(TranslationFormMixin, forms.ModelForm):
    class Meta:
        model = PriceLevel
        fields = ["name", "lodge", "description", "sort_order"]
        help_texts = {"name": "Example: Middle", "sort_order": "Lower numbers appear first (left in price tables)."}


def _plain(value):
    """1205.00 -> 1205 (inaonekana safi kwenye kisanduku)."""
    return value.quantize(1) if value is not None and value == value.to_integral() else value


class PriceGridForm(forms.Form):
    """Jedwali la bei la package: safu = idadi ya watu, nguzo = ngazi; kila kisanduku = high + low."""

    add_people = forms.IntegerField(label="Add a group size", required=False, min_value=1, max_value=50,
                                    help_text="Example: 7. A new empty row appears for it.")

    def __init__(self, *args, experience, **kwargs):
        super().__init__(*args, **kwargs)
        self.experience = experience
        self.levels = list(PriceLevel.objects.all())
        self.existing = {(p.people, p.level_id): p for p in experience.prices.all()}
        people = sorted({n for n, _ in self.existing}) or [2, 3, 4, 5, 6]
        extra = self.data.get("add_people") if self.is_bound else None
        if extra and str(extra).isdigit() and int(extra) not in people:
            people = sorted([*people, int(extra)])
        self.people = people
        for n in people:
            for lv in self.levels:
                price = self.existing.get((n, lv.id))
                for season in ("high", "low"):
                    self.fields[f"{season}_{n}_{lv.id}"] = forms.DecimalField(
                        required=False, min_value=0, max_digits=10, decimal_places=2,
                        initial=_plain(getattr(price, season, None)),
                        widget=forms.NumberInput(attrs={"step": "1", "inputmode": "decimal", "placeholder": "–",
                                                        "aria-label": f"{season.title()} season, {n} people, {lv.name}"}))

    def rows(self):
        return [(n, [(lv, self[f"high_{n}_{lv.id}"], self[f"low_{n}_{lv.id}"]) for lv in self.levels]) for n in self.people]

    def clean(self):
        data = super().clean()
        for n in self.people:
            for lv in self.levels:
                if data.get(f"low_{n}_{lv.id}") is not None and data.get(f"high_{n}_{lv.id}") is None:
                    self.add_error(f"high_{n}_{lv.id}", "Add the high season price too.")
        return data

    def save(self):
        """Kisanduku chenye bei ya high = bei inahifadhiwa; kisanduku kitupu = bei inafutwa."""
        for n in self.people:
            for lv in self.levels:
                high = self.cleaned_data.get(f"high_{n}_{lv.id}")
                low = self.cleaned_data.get(f"low_{n}_{lv.id}")
                price = self.existing.get((n, lv.id))
                if high is None:
                    if price:
                        price.delete()
                elif price:
                    if (price.high, price.low) != (high, low):
                        price.high, price.low = high, low
                        price.save()
                else:
                    Price.objects.create(experience=self.experience, level=lv, people=n, high=high, low=low)


class ThemeForm(forms.ModelForm):
    class Meta:
        model = Theme
        fields = ["name", "background", "surface", "accent", "accent_2", "text", "muted", "layout",
                  "show_glow", "hero_image"]
        widgets = {f: ColorInput() for f in ["background", "surface", "accent", "accent_2", "text", "muted"]}


class SiteSettingsForm(TranslationFormMixin, forms.ModelForm):
    class Meta:
        model = SiteSettings
        fields = ["brand_name", "tagline", "intro", "whatsapp_number", "default_theme", "logo", "footer_note"]
        widgets = {"intro": forms.Textarea(attrs={"rows": 3})}
        help_texts = {"tagline": "The big headline of the guest page. Put | before the words to highlight, "
                                 "e.g. Discover Zanzibar | & beyond"}


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ["hotel", "category", "experience", "service_label", "guest_name", "guests", "service_date",
                  "amount", "currency", "status", "notes"]
        widgets = {"service_date": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d"),
                   "notes": forms.Textarea(attrs={"rows": 2})}
        labels = {"category": "Service category", "experience": "Experience (hiari)",
                  "service_label": "Service description"}
        help_texts = {"hotel": "Check the Ref in the guest's WhatsApp message (e.g. ZAD-H001).",
                      "service_label": "Leave empty to use the selected service name.",
                      "amount": "Total amount the guest paid."}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["hotel"].queryset = Hotel.objects.order_by("ref_code")
        self.fields["hotel"].label_from_instance = lambda h: f"{h.ref_code} · {h.name}"
        self.fields["experience"].queryset = Experience.objects.select_related("category")
        self.fields["experience"].label_from_instance = lambda e: f"{e.category.name} › {e.name}"
        self.fields["service_label"].required = False

    def clean(self):
        data = super().clean()
        experience, category = data.get("experience"), data.get("category")
        if experience and not category:
            data["category"] = category = experience.category
        if experience and category and experience.category_id != category.pk:
            self.add_error("experience", "This experience is not in the selected category.")
        if not data.get("service_label"):
            if experience:
                data["service_label"] = f"{experience.name} ({experience.category.name})"
            elif category:
                data["service_label"] = category.name
            else:
                self.add_error("service_label", "Choose a service or describe it.")
        return data
