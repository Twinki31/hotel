from django.urls import include, path

from booking import views

urlpatterns = [
    path("", views.index, name="index"),
    path("health/", views.health, name="health"),
    path("rooms/", include("booking.urls_rooms")),
    path("bookings/", include("booking.urls_bookings")),
]

handler400 = views.bad_request
handler403 = views.permission_denied
handler404 = views.not_found
handler500 = views.server_error
