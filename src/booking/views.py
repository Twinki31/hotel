import json
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import wraps
from typing import Any

from django.db import transaction
from django.http import HttpRequest, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .models import Booking, Room


def _error(message: str, status: int = 400) -> JsonResponse:
    return JsonResponse(
        {"error": message}, status=status, json_dumps_params={"ensure_ascii": False}
    )


def _json_method(method: str):
    def decorator(view):
        @wraps(view)
        def wrapped(request: HttpRequest, *args, **kwargs):
            if request.method != method:
                return _error(f"Используйте метод {method} для этого запроса.", status=405)
            return view(request, *args, **kwargs)

        return wrapped

    return decorator


def _request_data(request: HttpRequest) -> dict[str, Any] | None:
    content_type = request.content_type or ""
    if content_type == "application/json":
        try:
            data = json.loads(request.body or b"{}")
        except (json.JSONDecodeError, UnicodeDecodeError):
            return None
        return data if isinstance(data, dict) else None
    return request.POST.dict()


def _positive_id(value: Any, label: str) -> tuple[int | None, JsonResponse | None]:
    invalid_id = f"{label} должен быть целым числом больше нуля."
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        return None, _error(invalid_id)
    try:
        parsed = int(value)
    except ValueError:
        return None, _error(invalid_id)
    if parsed <= 0:
        return None, _error(invalid_id)
    return parsed, None


def _iso_date(value: Any, label: str) -> tuple[date | None, JsonResponse | None]:
    if not isinstance(value, str) or not value:
        return None, _error(f"Укажите {label} в формате ГГГГ-ММ-ДД.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None, _error(f"Укажите действительную {label} в формате ГГГГ-ММ-ДД.")
    if parsed.isoformat() != value:
        return None, _error(f"Укажите {label} в формате ГГГГ-ММ-ДД.")
    return parsed, None


def index(request: HttpRequest):
    return render(request, "booking/index.html")


@_json_method("GET")
def health(request: HttpRequest) -> JsonResponse:
    return JsonResponse({"status": "ok"})


@csrf_exempt
@_json_method("POST")
def create_room(request: HttpRequest) -> JsonResponse:
    data = _request_data(request)
    if data is None:
        return _error("Тело запроса должно быть корректным JSON-объектом.")

    description = data.get("description")
    if not isinstance(description, str) or not description.strip():
        return _error("Укажите описание номера.")
    description = description.strip()
    if len(description) > 5000:
        return _error("Описание номера должно содержать не более 5000 символов.")

    invalid_price = "Цена должна быть больше нуля и содержать не более двух знаков после запятой."
    try:
        price = Decimal(str(data.get("price")))
    except (InvalidOperation, TypeError, ValueError):
        return _error(invalid_price)
    exponent = price.as_tuple().exponent
    if not isinstance(exponent, int) or price <= 0 or exponent < -2:
        return _error(invalid_price)
    if price >= Decimal("10000000000"):
        return _error("Цена должна быть меньше 10 000 000 000.")

    room = Room.objects.create(description=description, price=price)
    return JsonResponse({"room_id": room.pk}, status=201)


@csrf_exempt
@_json_method("POST")
def delete_room(request: HttpRequest) -> JsonResponse:
    data = _request_data(request)
    if data is None:
        return _error("Тело запроса должно быть корректным JSON-объектом.")
    room_id, error = _positive_id(data.get("room_id"), "ID номера")
    if error:
        return error
    deleted, _ = Room.objects.filter(id=room_id).delete()
    if not deleted:
        return _error("Номер не найден.", status=404)
    return JsonResponse({"deleted": True})


@_json_method("GET")
def list_rooms(request: HttpRequest) -> JsonResponse:
    sort_by = request.GET.get("sort_by", "created_at")
    order = request.GET.get("order", "asc")
    if sort_by not in {"price", "created_at"}:
        return _error(
            "Для параметра sort_by укажите price (цена) или created_at (дата добавления)."
        )
    if order not in {"asc", "desc"}:
        return _error("Для параметра order укажите asc (по возрастанию) или desc (по убыванию).")

    prefix = "-" if order == "desc" else ""
    rooms = Room.objects.order_by(f"{prefix}{sort_by}", f"{prefix}id")
    payload = [
        {
            "room_id": room.pk,
            "description": room.description,
            "price": f"{room.price:.2f}",
            "created_at": room.created_at.isoformat().replace("+00:00", "Z"),
        }
        for room in rooms
    ]
    return JsonResponse(payload, safe=False)


@csrf_exempt
@_json_method("POST")
def create_booking(request: HttpRequest) -> JsonResponse:
    data = _request_data(request)
    if data is None:
        return _error("Тело запроса должно быть корректным JSON-объектом.")

    room_id, error = _positive_id(data.get("room_id"), "ID номера")
    if error:
        return error
    date_start, error = _iso_date(data.get("date_start"), "дату заезда")
    if error:
        return error
    date_end, error = _iso_date(data.get("date_end"), "дату выезда")
    if error:
        return error
    if date_start >= date_end:
        return _error("Дата выезда должна быть позже даты заезда.")

    with transaction.atomic():
        room = Room.objects.select_for_update().filter(id=room_id).first()
        if room is None:
            return _error("Номер не найден.", status=404)
        overlap_exists = Booking.objects.filter(
            room=room,
            date_start__lt=date_end,
            date_end__gt=date_start,
        ).exists()
        if overlap_exists:
            return _error("Номер уже забронирован на эти даты.", status=409)
        booking = Booking.objects.create(
            room=room,
            date_start=date_start,
            date_end=date_end,
        )

    return JsonResponse({"booking_id": booking.pk}, status=201)


@csrf_exempt
@_json_method("POST")
def delete_booking(request: HttpRequest) -> JsonResponse:
    data = _request_data(request)
    if data is None:
        return _error("Тело запроса должно быть корректным JSON-объектом.")
    booking_id, error = _positive_id(data.get("booking_id"), "ID брони")
    if error:
        return error
    deleted, _ = Booking.objects.filter(id=booking_id).delete()
    if not deleted:
        return _error("Бронь не найдена.", status=404)
    return JsonResponse({"deleted": True})


@_json_method("GET")
def list_bookings(request: HttpRequest) -> JsonResponse:
    room_id, error = _positive_id(request.GET.get("room_id"), "ID номера")
    if error:
        return error
    if not Room.objects.filter(id=room_id).exists():
        return _error("Номер не найден.", status=404)

    bookings = Booking.objects.filter(room_id=room_id).order_by("date_start", "id")
    payload = [
        {
            "booking_id": booking.pk,
            "date_start": booking.date_start.isoformat(),
            "date_end": booking.date_end.isoformat(),
        }
        for booking in bookings
    ]
    return JsonResponse(payload, safe=False)


def bad_request(request: HttpRequest, exception=None) -> JsonResponse:
    return _error("Некорректный запрос.", status=400)


def permission_denied(request: HttpRequest, exception=None) -> JsonResponse:
    return _error("Доступ запрещён.", status=403)


def not_found(request: HttpRequest, exception=None) -> JsonResponse:
    return _error("Страница не найдена.", status=404)


def server_error(request: HttpRequest) -> JsonResponse:
    return _error("Внутренняя ошибка сервера.", status=500)
