FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VIRTUALENVS_CREATE=false

WORKDIR /app

RUN pip install --no-cache-dir poetry==2.2.1
COPY pyproject.toml poetry.lock README.md ./
COPY src ./src
RUN poetry install --only main --no-interaction --no-ansi

COPY manage.py schema.sql ./
RUN python manage.py collectstatic --noinput

EXPOSE 9000
CMD ["gunicorn", "hotel_service.wsgi:application", "--bind", "0.0.0.0:9000", "--workers", "3", "--access-logfile", "-"]
