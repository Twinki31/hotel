from django.core.validators import MinValueValidator
from django.db import models


class Room(models.Model):
    description = models.TextField()
    price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table = "rooms"
        indexes = [models.Index(fields=["price", "id"], name="rooms_price_id_idx")]


class Booking(models.Model):
    room = models.ForeignKey(Room, on_delete=models.CASCADE, related_name="bookings")
    date_start = models.DateField()
    date_end = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "bookings"
        indexes = [
            models.Index(
                fields=["room", "date_start", "date_end"],
                name="bookings_room_dates_idx",
            )
        ]
        ordering = ["date_start", "id"]
