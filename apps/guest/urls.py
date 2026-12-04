from django.urls import path

from . import views

app_name = "guest"

urlpatterns = [
    path("", views.landing, name="landing"),
    path("robots.txt", views.robots_txt, name="robots"),
    # Link ya QR: HAIBADILIKI KAMWE (QR zilizochapishwa zinategemea hii).
    path("h/<str:token>", views.hotel_page, name="hotel"),
    path("go/<str:token>/", views.book, name="book-general"),
    path("go/<str:token>/<slug:category_slug>/", views.book, name="book-category"),
    path("go/<str:token>/<slug:category_slug>/<slug:experience_slug>/", views.book, name="book-experience"),
]
