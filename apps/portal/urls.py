from django.contrib.auth import views as auth_views
from django.urls import path, reverse_lazy

from . import views
from .auth import PortalLoginView

app_name = "portal"

urlpatterns = [
    path("login/", PortalLoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(next_page=reverse_lazy("portal:login")), name="logout"),
    path("password/", auth_views.PasswordChangeView.as_view(
        template_name="portal/password.html", success_url=reverse_lazy("portal:password-done")), name="password"),
    path("password/done/", auth_views.PasswordChangeDoneView.as_view(template_name="portal/password_done.html"),
         name="password-done"),

    path("", views.DashboardView.as_view(), name="dashboard"),
    path("activity.xlsx", views.ActivityExportView.as_view(), name="activity-export"),

    path("hotels/", views.HotelListView.as_view(), name="hotels"),
    path("hotels/new/", views.HotelCreateView.as_view(), name="hotel-new"),
    path("hotels/qr-pack/", views.QRPackPrepareView.as_view(), name="qr-pack"),
    path("hotels/qr-pack.zip", views.QRPackView.as_view(), name="qr-pack-zip"),
    path("hotels/<int:pk>/", views.HotelDetailView.as_view(), name="hotel"),
    path("hotels/<int:pk>/edit/", views.HotelUpdateView.as_view(), name="hotel-edit"),
    path("hotels/<int:pk>/delete/", views.HotelDeleteView.as_view(), name="hotel-delete"),
    path("hotels/<int:pk>/qr/<str:kind>/", views.HotelQRView.as_view(), name="hotel-qr"),
    path("hotels/<int:pk>/qr-warm/", views.HotelQRWarmView.as_view(), name="hotel-qr-warm"),

    path("services/", views.ServicesView.as_view(), name="services"),
    path("services/categories/new/", views.CategoryCreateView.as_view(), name="category-new"),
    path("services/categories/<int:pk>/", views.CategoryUpdateView.as_view(), name="category-edit"),
    path("services/categories/<int:pk>/delete/", views.CategoryDeleteView.as_view(), name="category-delete"),
    path("services/experiences/new/", views.ExperienceCreateView.as_view(), name="experience-new"),
    path("services/experiences/<int:pk>/", views.ExperienceUpdateView.as_view(), name="experience-edit"),
    path("services/experiences/<int:pk>/delete/", views.ExperienceDeleteView.as_view(), name="experience-delete"),
    path("services/experiences/<int:pk>/prices/", views.ExperiencePricesView.as_view(), name="experience-prices"),
    path("services/levels/new/", views.PriceLevelCreateView.as_view(), name="level-new"),
    path("services/levels/<int:pk>/", views.PriceLevelUpdateView.as_view(), name="level-edit"),
    path("services/levels/<int:pk>/delete/", views.PriceLevelDeleteView.as_view(), name="level-delete"),

    path("appearance/", views.AppearanceView.as_view(), name="appearance"),
    path("appearance/settings/", views.SiteSettingsView.as_view(), name="settings"),
    path("appearance/themes/new/", views.ThemeCreateView.as_view(), name="theme-new"),
    path("appearance/themes/<int:pk>/", views.ThemeUpdateView.as_view(), name="theme-edit"),
    path("appearance/themes/<int:pk>/delete/", views.ThemeDeleteView.as_view(), name="theme-delete"),

    path("bookings/", views.BookingListView.as_view(), name="bookings"),
    path("bookings/new/", views.BookingCreateView.as_view(), name="booking-new"),
    path("bookings/<int:pk>/", views.BookingUpdateView.as_view(), name="booking-edit"),
    path("bookings/<int:pk>/delete/", views.BookingDeleteView.as_view(), name="booking-delete"),

    path("reports/", views.ReportView.as_view(), name="reports"),
    path("reports/export.xlsx", views.ReportExportView.as_view(), name="report-export"),
    path("reports/report.pdf", views.ReportPDFView.as_view(), name="report-pdf"),
]
