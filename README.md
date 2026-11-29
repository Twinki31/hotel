# Hotel booking service

Небольшой сервис на Django + PostgreSQL для управления гостиничными номерами и
их бронированиями. Все API-ответы, включая ошибки, возвращаются в JSON.

## Быстрый запуск

Требуются Docker и Docker Compose.

```bash
docker-compose up --build
```

После запуска доступны:

- веб-интерфейс: <http://localhost:9000/>;
- API: <http://localhost:9000/rooms/> и <http://localhost:9000/bookings/>;
- проверка состояния: <http://localhost:9000/health/>.

PostgreSQL хранит данные в Docker volume `postgres_data`, поэтому они не
исчезают после перезапуска контейнеров. При первом старте таблицы создаются из
`schema.sql`.

## API

Тело POST-запроса можно передавать как `application/x-www-form-urlencoded`
(обычный `curl -d`) или как `application/json`.

### Добавить номер

`POST /rooms/create`

Параметры:

- `description` — непустое текстовое описание;
- `price` — цена за ночь, положительное число, не более двух знаков после
  запятой.

```bash
curl -X POST \
  -d "description=Двухместный номер с видом на море" \
  -d "price=7500.00" \
  http://localhost:9000/rooms/create
```

Ответ: `{"room_id": 1}` (HTTP 201).

### Удалить номер и его бронирования

`POST /rooms/delete`

```bash
curl -X POST -d "room_id=1" http://localhost:9000/rooms/delete
```

Ответ: `{"deleted": true}`. Брони удаляются каскадно.

### Получить список номеров

`GET /rooms/list`

Query-параметры:

- `sort_by`: `price` или `created_at` (по умолчанию `created_at`);
- `order`: `asc` или `desc` (по умолчанию `asc`).

```bash
curl "http://localhost:9000/rooms/list?sort_by=price&order=desc"
```

Пример ответа:

```json
[
  {
    "room_id": 1,
    "description": "Двухместный номер с видом на море",
    "price": "7500.00",
    "created_at": "2026-11-28T12:00:00Z"
  }
]
```

### Добавить бронь

`POST /bookings/create`

Параметры: `room_id`, `date_start`, `date_end`. Даты имеют формат
`YYYY-MM-DD`; дата окончания должна быть позже даты начала. Интервал считается
полуоткрытым: `[date_start, date_end)`, поэтому выезд и следующий заезд могут
быть в один день.

```bash
curl -X POST \
  -d "room_id=1" \
  -d "date_start=2026-12-30" \
  -d "date_end=2027-01-02" \
  http://localhost:9000/bookings/create
```

Ответ: `{"booking_id": 1}` (HTTP 201). При пересечении с существующей бронью
возвращается HTTP 409 и, например,
`{"error": "Номер уже забронирован на эти даты."}`.

### Удалить бронь

`POST /bookings/delete`

```bash
curl -X POST -d "booking_id=1" http://localhost:9000/bookings/delete
```

Ответ: `{"deleted": true}`.

### Получить брони номера

`GET /bookings/list?room_id=1`

```bash
curl "http://localhost:9000/bookings/list?room_id=1"
```

Пример ответа (отсортирован по `date_start`, затем по ID):

```json
[
  {
    "booking_id": 1,
    "date_start": "2026-12-30",
    "date_end": "2027-01-02"
  }
]
```

## Ошибки

API возвращает сообщение на русском в поле `error`. В веб-интерфейсе оно
появляется во всплывающем уведомлении в правом нижнем углу. Например, чтобы
увидеть ошибку проверки дат, укажите одинаковые даты заезда и выезда и нажмите
«Забронировать».

JSON-ответ с той же ошибкой можно посмотреть командой:

```bash
curl -i -d "room_id=1" -d "date_start=2027-06-20" -d "date_end=2027-06-20" \
  http://localhost:9000/bookings/create
```

Сервис вернёт `{"error": "Дата выезда должна быть позже даты заезда."}` с HTTP 400.
Основные коды ошибок:

- `400` — отсутствуют или некорректны параметры;
- `404` — номер или бронь не найдены;
- `405` — неверный HTTP-метод;
- `409` — даты бронирования пересекаются с существующей бронью.

## Локальная разработка и тесты

Зависимости управляются Poetry:

```bash
cp .env.example .env
poetry install
poetry run pytest
poetry run ruff check .
poetry run pre-commit install
```

Настройки загружаются классом `AppSettings` (`pydantic-settings`) из `.env` и
переменных окружения; переменные окружения имеют приоритет. Скопируйте
`.env.example` в `.env` и измените секреты. Сам `.env` исключён из Git и Docker
build context.

Для запуска с локальным PostgreSQL укажите его параметры в `.env`, примените
`schema.sql` и выполните:

```bash
poetry run python manage.py runserver 0.0.0.0:9000
```

## Устройство проекта

- `src/hotel_service/` — конфигурация, настройки Django и корневые URL;
- `src/booking/` — модели, HTTP-хендлеры, маршруты и веб-интерфейс;
- `tests/` — автоматизированные тесты на pytest;
- `schema.sql` — создание таблиц и индексов PostgreSQL;
- `Dockerfile`, `docker-compose.yml` — воспроизводимый запуск приложения и БД.
- `.github/workflows/ci.yml` — CI с линтингом, форматированием и тестами.

Проверка пересечений выполняется внутри транзакции с блокировкой строки номера.
Таким образом, параллельные запросы на один номер сериализуются и не могут
создать конфликтующие брони. PostgreSQL exclusion constraint дополнительно
гарантирует отсутствие пересечений на уровне БД. Индексы ускоряют сортировку
номеров и поиск броней по номеру и датам.

