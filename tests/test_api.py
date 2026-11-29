import json
from datetime import date
from decimal import Decimal

from django.test import TestCase

from booking.models import Booking, Room


class RoomApiTests(TestCase):
    def test_create_room_accepts_form_and_json(self):
        response = self.client.post(
            "/rooms/create",
            {"description": "Standard", "price": "2500.50"},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Room.objects.get().price, Decimal("2500.50"))

        response = self.client.post(
            "/rooms/create",
            json.dumps({"description": "Suite", "price": 5000}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Room.objects.count(), 2)

    def test_create_room_validates_input(self):
        cases = [
            ({"description": "", "price": "10"}, "Укажите описание номера."),
            ({"description": "Room", "price": "0"}, "Цена должна быть больше нуля"),
            ({"description": "Room", "price": "1.001"}, "Цена должна быть больше нуля"),
            ({"description": "Room", "price": "NaN"}, "Цена должна быть больше нуля"),
            ({"description": "Room", "price": "sNaN"}, "Цена должна быть больше нуля"),
            ({"description": "Room", "price": "Infinity"}, "Цена должна быть больше нуля"),
        ]
        for payload, error_fragment in cases:
            with self.subTest(payload=payload):
                response = self.client.post("/rooms/create", payload)
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_fragment, response.json()["error"])

    def test_list_rooms_sorts_by_price_and_created_at(self):
        expensive = Room.objects.create(description="Suite", price="9000")
        cheap = Room.objects.create(description="Standard", price="2000")

        response = self.client.get("/rooms/list?sort_by=price&order=asc")
        self.assertEqual(
            [item["room_id"] for item in response.json()],
            [cheap.pk, expensive.pk],
        )
        self.assertEqual(response.json()[0]["price"], "2000.00")

        response = self.client.get("/rooms/list?sort_by=created_at&order=desc")
        self.assertEqual(
            [item["room_id"] for item in response.json()],
            [cheap.pk, expensive.pk],
        )

    def test_delete_room_cascades_bookings(self):
        room = Room.objects.create(description="Room", price="100")
        Booking.objects.create(
            room=room,
            date_start=date(2027, 1, 1),
            date_end=date(2027, 1, 2),
        )
        response = self.client.post("/rooms/delete", {"room_id": room.pk})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Room.objects.exists())
        self.assertFalse(Booking.objects.exists())

    def test_invalid_sort_returns_json_error(self):
        response = self.client.get("/rooms/list?sort_by=name")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Для параметра sort_by", response.json()["error"])


class BookingApiTests(TestCase):
    def setUp(self):
        self.room = Room.objects.create(description="Room", price="1000")

    def create_booking(self, start="2027-06-20", end="2027-06-25"):
        return self.client.post(
            "/bookings/create",
            {"room_id": self.room.pk, "date_start": start, "date_end": end},
        )

    def test_create_and_list_bookings_in_start_date_order(self):
        later = self.create_booking("2027-07-10", "2027-07-12").json()["booking_id"]
        earlier = self.create_booking("2027-06-10", "2027-06-12").json()["booking_id"]

        response = self.client.get(f"/bookings/list?room_id={self.room.pk}")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            [
                {
                    "booking_id": earlier,
                    "date_start": "2027-06-10",
                    "date_end": "2027-06-12",
                },
                {
                    "booking_id": later,
                    "date_start": "2027-07-10",
                    "date_end": "2027-07-12",
                },
            ],
        )

    def test_rejects_every_kind_of_overlap(self):
        self.create_booking()
        overlaps = [
            ("2027-06-19", "2027-06-21"),
            ("2027-06-23", "2027-06-27"),
            ("2027-06-21", "2027-06-24"),
            ("2027-06-19", "2027-06-27"),
            ("2027-06-20", "2027-06-25"),
        ]
        for start, end in overlaps:
            with self.subTest(start=start, end=end):
                response = self.create_booking(start, end)
                self.assertEqual(response.status_code, 409)
                self.assertEqual(response.json(), {"error": "Номер уже забронирован на эти даты."})
        self.assertEqual(Booking.objects.count(), 1)

    def test_allows_adjacent_booking(self):
        self.create_booking()
        response = self.create_booking("2027-06-25", "2027-06-27")
        self.assertEqual(response.status_code, 201)

    def test_validates_dates_and_room(self):
        invalid_cases = [
            ("", "2027-03-02", "Укажите дату заезда"),
            ("2027-02-30", "2027-03-02", "Укажите действительную дату заезда"),
            ("20-01-01", "2027-03-02", "Укажите действительную дату заезда"),
            ("2027-03-02", "", "Укажите дату выезда"),
            ("2027-03-02", "2027-03-02", "Дата выезда должна быть позже даты заезда."),
            ("2027-03-03", "2027-03-02", "Дата выезда должна быть позже даты заезда."),
        ]
        for start, end, error_fragment in invalid_cases:
            with self.subTest(start=start, end=end):
                response = self.create_booking(start, end)
                self.assertEqual(response.status_code, 400)
                self.assertIn(error_fragment, response.json()["error"])

        response = self.client.post(
            "/bookings/create",
            {"room_id": 9999, "date_start": "2027-01-01", "date_end": "2027-01-02"},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Номер не найден."})

    def test_delete_booking(self):
        booking_id = self.create_booking().json()["booking_id"]
        response = self.client.post("/bookings/delete", {"booking_id": booking_id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Booking.objects.exists())

    def test_missing_objects_return_404(self):
        response = self.client.get("/bookings/list?room_id=999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Номер не найден."})
        response = self.client.post("/bookings/delete", {"booking_id": 999})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Бронь не найдена."})


class ProtocolTests(TestCase):
    def test_delete_endpoints_reject_non_integer_json_ids(self):
        room = Room.objects.create(description="Room", price="100")
        booking = Booking.objects.create(
            room=room,
            date_start=date(2027, 1, 1),
            date_end=date(2027, 1, 2),
        )
        for path, field, record_id in [
            ("/rooms/delete", "room_id", room.pk),
            ("/bookings/delete", "booking_id", booking.pk),
        ]:
            for invalid_id in (record_id + 0.5, float(record_id), True):
                with self.subTest(path=path, invalid_id=invalid_id):
                    response = self.client.post(
                        path, {field: invalid_id}, content_type="application/json"
                    )
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("error", response.json())
                    self.assertTrue(Room.objects.filter(pk=room.pk).exists())
                    self.assertTrue(Booking.objects.filter(pk=booking.pk).exists())

    def test_malformed_json_returns_json_error(self):
        response = self.client.post("/rooms/create", "not json", content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(), {"error": "Тело запроса должно быть корректным JSON-объектом."}
        )

    def test_health(self):
        self.assertEqual(self.client.get("/health/").json(), {"status": "ok"})

    def test_unknown_endpoint_returns_json_error(self):
        response = self.client.get("/does-not-exist")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"error": "Страница не найдена."})

    def test_wrong_method_returns_json_error(self):
        response = self.client.get("/rooms/create")
        self.assertEqual(response.status_code, 405)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(response.json(), {"error": "Используйте метод POST для этого запроса."})
