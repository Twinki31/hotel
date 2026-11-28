from django.urls import path

from . import views

urlpatterns = [
    path("create", views.create_booking, name="create_booking"),
    path("delete", views.delete_booking, name="delete_booking"),
    path("list", views.list_bookings, name="list_bookings"),
]
