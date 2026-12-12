import io
import json
import zipfile

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Count, ProtectedError, Q
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.text import slugify
from django.views.generic import CreateView, DeleteView, FormView, ListView, TemplateView, UpdateView, View

from apps.bookings.models import Booking
from apps.catalog.models import Category, Experience, PriceLevel
from apps.core.models import SiteSettings, Theme
from apps.hotels.models import Hotel

from . import charts, exports, pdf, qr, stats
from .forms import (BookingForm, CategoryForm, ExperienceForm, HotelForm, PriceGridForm, PriceLevelForm, SiteSettingsForm,
                    ThemeForm)


class StaffRequired(LoginRequiredMixin, UserPassesTestMixin):
    login_url = reverse_lazy("portal:login")

    def test_func(self):
        return self.request.user.is_staff


class FormPage(StaffRequired):
    """CreateView/UpdateView zote zinatumia template moja ya form."""

    template_name = "portal/form.html"
    title = ""
    back_url = None
    success_message = "Saved."

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["title"] = self.title or (f"Edit {self.object}" if getattr(self, "object", None) else "New")
        ctx["back_url"] = self.back_url
        ctx["delete_url"] = self.get_delete_url() if getattr(self, "object", None) else None
        return ctx

    def get_delete_url(self):
        return None

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, self.success_message)
        return response


class ConfirmDelete(StaffRequired, DeleteView):
    template_name = "portal/confirm_delete.html"
    warning = ""

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "warning": self.warning, "back_url": self.success_url}

    def form_valid(self, form):
        try:
            response = super().form_valid(form)
        except ProtectedError:
            messages.error(self.request, "This cannot be deleted because it has bookings. Pause it instead.")
            return redirect(self.success_url)
        messages.success(self.request, "Deleted.")
        return response


# --- Dashboard ----------------------------------------------------------------


class DashboardView(StaffRequired, TemplateView):
    template_name = "portal/dashboard.html"

    def get_context_data(self, **kwargs):
        period = stats.period_from_request(self.request)
        rows = stats.hotel_rows(period)
        daily = stats.daily_series(period)
        chart = charts.trend_chart(daily)
        ranked = sorted([r for r in rows if r["visitors"] or r["clicks"] or r["bookings"]],
                        key=lambda r: (-r["visitors"], -r["clicks"]))[:10]
        summary = stats.summary(period)
        before = stats.summary(stats.previous(period))
        # Preview ya poster ya QR (hoteli iliyochaguliwa kwa ?qr=, au ya kwanza hai)
        qr_hotels = list(Hotel.objects.filter(is_active=True).order_by("ref_code"))
        qr_hotel = next((x for x in qr_hotels if str(x.pk) == self.request.GET.get("qr")), qr_hotels[0] if qr_hotels else None)
        return {
            "qr_hotels": qr_hotels,
            "qr_hotel": qr_hotel,
            "qr_fp": qr.fingerprint(qr_hotel, SiteSettings.load()) if qr_hotel else "",
            "qr_url": qr.hotel_url(qr_hotel) if qr_hotel else "",
            "qr_temp_domain": "onrender.com" in qr.hotel_url(qr_hotel) or "localhost" in qr.hotel_url(qr_hotel) if qr_hotel else False,
            **super().get_context_data(**kwargs),
            "period": period,
            "ranges": stats.RANGES,
            "summary": summary,
            # ↑/↓ dhidi ya kipindi kilichopita + mistari midogo ya mwenendo kwa kila KPI
            "delta": {k: stats.change(getattr(summary, k), getattr(before, k)) for k in ("scans", "visitors", "clicks", "bookings")},
            "spark": {"scans": charts.sparkline([d["scans"] for d in daily]),
                      "visitors": charts.sparkline([d["visitors"] for d in daily]),
                      "clicks": charts.sparkline([d["clicks"] for d in daily])},
            "funnel": charts.funnel(summary),
            "activity": stats.recent_activity(),
            "chart": chart,
            "chart_json": json.dumps(chart["points"]),
            "daily": daily,
            "top_hotels": charts.bar_rows(ranked, "visitors"),
            "top_services": charts.bar_rows(stats.top_services(period), "n"),
            "devices": stats.device_split(period),
            "hotel_counts": stats.lifetime_counts(),
            "site": SiteSettings.load(),
        }


# --- Hotels -------------------------------------------------------------------


class HotelListView(StaffRequired, TemplateView):
    template_name = "portal/hotels/list.html"

    def get_context_data(self, **kwargs):
        period = stats.period_from_request(self.request)
        q = self.request.GET.get("q", "").strip()
        rows = stats.hotel_rows(period)
        if q:
            rows = [r for r in rows if q.lower() in f"{r['hotel'].name} {r['hotel'].area} {r['hotel'].ref_code}".lower()]
        return {**super().get_context_data(**kwargs), "rows": rows, "period": period, "ranges": stats.RANGES, "q": q}


class HotelDetailView(StaffRequired, TemplateView):
    template_name = "portal/hotels/detail.html"

    def get_context_data(self, **kwargs):
        hotel = get_object_or_404(Hotel, pk=self.kwargs["pk"])
        period = stats.period_from_request(self.request)
        chart = charts.trend_chart(stats.daily_series(period, hotel))
        return {
            **super().get_context_data(**kwargs),
            "hotel": hotel, "period": period, "ranges": stats.RANGES,
            "summary": stats.summary(period, hotel),
            "chart": chart, "chart_json": json.dumps(chart["points"]),
            "top_services": charts.bar_rows(stats.top_services(period, hotel), "n"),
            "public_url": qr.hotel_url(hotel),
            "qr_fp": qr.fingerprint(hotel, SiteSettings.load()),
            "recent_bookings": hotel.bookings.select_related("category")[:8],
        }


class HotelCreateView(FormPage, CreateView):
    model, form_class, title = Hotel, HotelForm, "Add hotel"
    back_url = reverse_lazy("portal:hotels")
    success_message = "Hotel added. Its QR code is ready to download."

    def get_success_url(self):
        return reverse("portal:hotel", args=[self.object.pk])


class HotelUpdateView(FormPage, UpdateView):
    model, form_class = Hotel, HotelForm

    def get_success_url(self):
        return reverse("portal:hotel", args=[self.object.pk])

    def get_context_data(self, **kwargs):
        self.back_url = reverse("portal:hotel", args=[self.object.pk])
        return super().get_context_data(**kwargs)

    def get_delete_url(self):
        return reverse("portal:hotel-delete", args=[self.object.pk])


class HotelDeleteView(ConfirmDelete):
    model = Hotel
    success_url = reverse_lazy("portal:hotels")
    warning = ("All scans and clicks of this hotel will be deleted and its printed QR code will stop working. "
               "To end a partnership, it is better to pause the hotel (untick Active).")


class HotelQRView(StaffRequired, View):
    def get(self, request, pk, kind):
        hotel = get_object_or_404(Hotel, pk=pk)
        if kind not in qr.FILES:
            raise Http404
        site = SiteSettings.load()
        _ext, content_type, suffix, _make = qr.FILES[kind]
        response = HttpResponse(qr.get_file(hotel, site, kind), content_type=content_type)
        disposition = "inline" if request.GET.get("preview") else "attachment"
        response["Content-Disposition"] = f'{disposition}; filename="{hotel.ref_code}-{slugify(hotel.name)}-{suffix}"'
        if request.GET.get("v"):  # link yenye alama ya toleo: browser inaweza kuiweka muda mrefu
            response["Cache-Control"] = "private, max-age=2592000, immutable"
        return response


class HotelQRWarmView(StaffRequired, View):
    """Tayarisha (tengeneza na hifadhi) files za ZIP kwa hoteli moja. Ukurasa wa maandalizi unaita hii
    hoteli moja baada ya nyingine, ili kila ombi libaki chini ya muda wa server."""

    def post(self, request, pk):
        hotel = get_object_or_404(Hotel, pk=pk, is_active=True)
        site = SiteSettings.load()
        fp = qr.fingerprint(hotel, site)
        for kind in qr.PACK:
            qr.get_file(hotel, site, kind, fp)
        return JsonResponse({"ok": True, "ref": hotel.ref_code})


class QRPackPrepareView(StaffRequired, TemplateView):
    """Ukurasa wenye progress: unatayarisha hoteli zilizobaki, kisha unapakua ZIP yenyewe."""

    template_name = "portal/hotels/qr_pack.html"

    def get_context_data(self, **kwargs):
        site = SiteSettings.load()
        hotels = list(Hotel.objects.filter(is_active=True).order_by("ref_code"))
        rows = []
        for hotel in hotels:
            fp = qr.fingerprint(hotel, site)
            ready = all(qr.is_cached(hotel, site, k, qr.FILES[k][0], fp) for k in qr.PACK if k != "svg")
            rows.append({"hotel": hotel, "ready": ready,
                         "warm_url": reverse("portal:hotel-qr-warm", args=[hotel.pk])})
        todo = sum(not r["ready"] for r in rows)
        return super().get_context_data(rows=rows, todo=todo, done=len(rows) - todo, **kwargs)


class QRPackView(StaffRequired, View):
    """Poster A4 (PDF) + QR za PNG/SVG za hoteli zote hai, ndani ya ZIP moja (kwa kuchapisha kwa pamoja).
    Files zinachukuliwa kutoka storage (zilizotayarishwa), kwa hiyo ZIP inatoka haraka."""

    folders = {"poster": "posters-A4", "pdf": "cards-A6", "png": "qr", "svg": "qr"}

    def get(self, request):
        site = SiteSettings.load()
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for hotel in Hotel.objects.filter(is_active=True).order_by("ref_code"):
                name = f"{hotel.ref_code}-{slugify(hotel.name)}"
                fp = qr.fingerprint(hotel, site)
                for kind in qr.PACK:
                    zf.writestr(f"{self.folders[kind]}/{name}-{qr.FILES[kind][2]}", qr.get_file(hotel, site, kind, fp))
        response = HttpResponse(buffer.getvalue(), content_type="application/zip")
        response["Content-Disposition"] = 'attachment; filename="zanzibar-after-dark-qr-codes.zip"'
        return response


# --- Huduma -------------------------------------------------------------------


class ServicesView(StaffRequired, TemplateView):
    template_name = "portal/services/list.html"

    def get_context_data(self, **kwargs):
        categories = Category.objects.prefetch_related("experiences__prices").annotate(n=Count("experiences"))
        return {**super().get_context_data(**kwargs), "categories": categories, "levels": PriceLevel.objects.all()}


class CategoryCreateView(FormPage, CreateView):
    model, form_class, title = Category, CategoryForm, "Add service category"
    back_url = success_url = reverse_lazy("portal:services")


class CategoryUpdateView(FormPage, UpdateView):
    model, form_class = Category, CategoryForm
    back_url = success_url = reverse_lazy("portal:services")

    def get_delete_url(self):
        return reverse("portal:category-delete", args=[self.object.pk])


class CategoryDeleteView(ConfirmDelete):
    model = Category
    success_url = reverse_lazy("portal:services")
    warning = "All experiences in this category are deleted too. Past bookings are kept."


class ExperienceCreateView(FormPage, CreateView):
    model, form_class, title = Experience, ExperienceForm, "Add experience"
    back_url = success_url = reverse_lazy("portal:services")

    def get_initial(self):
        return {"category": self.request.GET.get("category")}


class ExperienceUpdateView(FormPage, UpdateView):
    model, form_class = Experience, ExperienceForm
    back_url = success_url = reverse_lazy("portal:services")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["extra_url"] = reverse("portal:experience-prices", args=[self.object.pk])
        ctx["extra_label"] = "Prices table"
        return ctx

    def get_delete_url(self):
        return reverse("portal:experience-delete", args=[self.object.pk])


class ExperienceDeleteView(ConfirmDelete):
    model = Experience
    success_url = reverse_lazy("portal:services")


class ExperiencePricesView(StaffRequired, FormView):
    """Bei za package (watu x ngazi x msimu) kwenye jedwali moja."""

    template_name = "portal/services/prices.html"
    form_class = PriceGridForm

    def dispatch(self, request, *args, **kwargs):
        self.experience = get_object_or_404(Experience.objects.select_related("category"), pk=kwargs["pk"])
        return super().dispatch(request, *args, **kwargs)

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "experience": self.experience}

    def get_context_data(self, **kwargs):
        return {**super().get_context_data(**kwargs), "experience": self.experience,
                "back_url": reverse("portal:services")}

    def form_valid(self, form):
        form.save()
        if form.cleaned_data.get("add_people"):
            messages.success(self.request, "Row added. Fill in its prices and save.")
            return redirect(reverse("portal:experience-prices", args=[self.experience.pk]))
        messages.success(self.request, "Prices saved.")
        return redirect(reverse("portal:services"))


class PriceLevelCreateView(FormPage, CreateView):
    model, form_class, title = PriceLevel, PriceLevelForm, "Add accommodation level"
    back_url = success_url = reverse_lazy("portal:services")


class PriceLevelUpdateView(FormPage, UpdateView):
    model, form_class = PriceLevel, PriceLevelForm
    back_url = success_url = reverse_lazy("portal:services")

    def get_delete_url(self):
        return reverse("portal:level-delete", args=[self.object.pk])


class PriceLevelDeleteView(ConfirmDelete):
    model = PriceLevel
    success_url = reverse_lazy("portal:services")
    warning = "All prices for this level are deleted too, on every package."


# --- Muonekano na mipangilio ---------------------------------------------------


class AppearanceView(StaffRequired, TemplateView):
    template_name = "portal/appearance.html"

    def get_context_data(self, **kwargs):
        site = SiteSettings.load()
        themes = Theme.objects.annotate(n_hotels=Count("hotels"))
        return {**super().get_context_data(**kwargs), "site": site, "themes": themes}


class SiteSettingsView(FormPage, UpdateView):
    form_class, title = SiteSettingsForm, "Brand & WhatsApp settings"
    back_url = success_url = reverse_lazy("portal:appearance")

    def get_object(self, queryset=None):
        return SiteSettings.load()


class ThemeCreateView(FormPage, CreateView):
    model, form_class, title = Theme, ThemeForm, "New theme"
    template_name = "portal/theme_form.html"
    back_url = success_url = reverse_lazy("portal:appearance")


class ThemeUpdateView(FormPage, UpdateView):
    model, form_class = Theme, ThemeForm
    template_name = "portal/theme_form.html"
    back_url = success_url = reverse_lazy("portal:appearance")

    def get_delete_url(self):
        return reverse("portal:theme-delete", args=[self.object.pk])


class ThemeDeleteView(ConfirmDelete):
    model = Theme
    success_url = reverse_lazy("portal:appearance")
    warning = "Hotels using this theme go back to the default theme."

    def form_valid(self, form):
        if SiteSettings.load().default_theme_id == self.object.pk:
            messages.error(self.request, "This is the default theme. Choose another default in Brand settings first.")
            return redirect(self.success_url)
        return super().form_valid(form)


# --- Bookings -----------------------------------------------------------------


class BookingListView(StaffRequired, ListView):
    template_name = "portal/bookings/list.html"
    paginate_by = 50

    def get_queryset(self):
        self.period = stats.month_period(self.request.GET.get("month"))
        qs = Booking.objects.select_related("hotel").filter(
            service_date__gte=self.period.start, service_date__lte=self.period.end)
        self.hotel_id = self.request.GET.get("hotel") or ""
        if self.hotel_id.isdigit():
            qs = qs.filter(hotel_id=self.hotel_id)
        self.q = self.request.GET.get("q", "").strip()
        if self.q:
            qs = qs.filter(Q(service_label__icontains=self.q) | Q(guest_name__icontains=self.q)
                           | Q(hotel__name__icontains=self.q) | Q(hotel__ref_code__iexact=self.q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        confirmed = self.object_list.filter(status=Booking.STATUS_CONFIRMED)
        return {**ctx, "period": self.period, "month": f"{self.period.start:%Y-%m}", "hotel_id": self.hotel_id,
                "q": self.q, "hotels": Hotel.objects.order_by("ref_code"),
                "money": stats._money_by_currency(confirmed)}


class BookingCreateView(FormPage, CreateView):
    model, form_class, title = Booking, BookingForm, "Record a booking"
    back_url = success_url = reverse_lazy("portal:bookings")
    success_message = "Booking saved and commission calculated."

    def get_initial(self):
        return {"hotel": self.request.GET.get("hotel")}

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        return super().form_valid(form)


class BookingUpdateView(FormPage, UpdateView):
    model, form_class = Booking, BookingForm
    back_url = success_url = reverse_lazy("portal:bookings")

    def get_delete_url(self):
        return reverse("portal:booking-delete", args=[self.object.pk])


class BookingDeleteView(ConfirmDelete):
    model = Booking
    success_url = reverse_lazy("portal:bookings")
    warning = "Tip: setting the status to Cancelled keeps the history instead."


# --- Ripoti -------------------------------------------------------------------


class ReportView(StaffRequired, TemplateView):
    template_name = "portal/reports.html"

    def get_context_data(self, **kwargs):
        period = stats.month_period(self.request.GET.get("month"))
        rows = stats.hotel_rows(period)
        return {**super().get_context_data(**kwargs), "period": period, "month": f"{period.start:%Y-%m}",
                "rows": rows, "totals": stats.totals_by_currency(rows)}


class ReportExportView(StaffRequired, View):
    def get(self, request):
        period = stats.month_period(request.GET.get("month"))
        rows = stats.hotel_rows(period)
        return exports.monthly_report(period, rows, stats.totals_by_currency(rows))


class ReportPDFView(StaffRequired, View):
    """PDF ya ripoti ya mwezi; ?hotel=<pk> = taarifa ya hoteli moja."""

    def get(self, request):
        period = stats.month_period(request.GET.get("month"))
        rows = stats.hotel_rows(period)
        hotel_id = request.GET.get("hotel")
        if hotel_id:
            row = next((r for r in rows if str(r["hotel"].pk) == hotel_id), None)
            if row is None:
                raise Http404("Hoteli haipo")
            return pdf.hotel_statement(period, row)
        return pdf.monthly_report(period, rows, stats.totals_by_currency(rows))


class ActivityExportView(StaffRequired, View):
    def get(self, request):
        return exports.raw_events(stats.period_from_request(request))
