from django.urls import path

from . import views

app_name = "guest"

urlpatterns = [
    path("", views.landing, name="landing"),  # ukurasa wa services (umma)
    path("admin", views.admin_entry),
    path("admin/", views.admin_entry, name="admin"),  # mlango wa dashboard
    path("robots.txt", views.robots_txt, name="robots"),
    # Link ya QR: HAIBADILIKI KAMWE (QR zilizochapishwa zinategemea hii).
    path("h/<str:token>", views.hotel_page, name="hotel"),
    # Kurasa za maelezo ya kila huduma (hazihesabu scan; Book bado inabeba Ref ya hoteli).
    # Fomu ya booking (kabla ya kurasa za maelezo ili "book" isichukuliwe kama slug ya huduma).
    path("h/<str:token>/<slug:category_slug>/book/", views.booking_form, name="booking-form-category"),
    path("h/<str:token>/<slug:category_slug>/<slug:experience_slug>/book/", views.booking_form,
         name="booking-form-experience"),
    path("h/<str:token>/<slug:category_slug>/", views.detail, name="detail-category"),
    path("h/<str:token>/<slug:category_slug>/<slug:experience_slug>/", views.detail, name="detail-experience"),
    path("h/<str:token>/<slug:category_slug>/<slug:experience_slug>/route/", views.route, name="route"),
    path("go/<str:token>/", views.book, name="book-general"),
    path("go/<str:token>/<slug:category_slug>/", views.book, name="book-category"),
    path("go/<str:token>/<slug:category_slug>/<slug:experience_slug>/", views.book, name="book-experience"),
]
