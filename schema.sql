CREATE TABLE IF NOT EXISTS rooms (
    id BIGSERIAL PRIMARY KEY,
    description TEXT NOT NULL CHECK (length(btrim(description)) > 0),
    price NUMERIC(12, 2) NOT NULL CHECK (price > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS rooms_created_at_id_idx ON rooms (created_at, id);
CREATE INDEX IF NOT EXISTS rooms_price_id_idx ON rooms (price, id);

CREATE TABLE IF NOT EXISTS bookings (
    id BIGSERIAL PRIMARY KEY,
    room_id BIGINT NOT NULL REFERENCES rooms(id) ON DELETE CASCADE,
    date_start DATE NOT NULL,
    date_end DATE NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT bookings_valid_dates CHECK (date_start < date_end)
);

CREATE INDEX IF NOT EXISTS bookings_room_dates_idx
    ON bookings (room_id, date_start, date_end);

-- Дополнительная гарантия целостности на уровне PostgreSQL. Приложение также
-- блокирует строку номера перед проверкой, чтобы вернуть понятную ошибку 409.
CREATE EXTENSION IF NOT EXISTS btree_gist;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'bookings_no_date_overlap'
          AND conrelid = 'bookings'::regclass
    ) THEN
        ALTER TABLE bookings
            ADD CONSTRAINT bookings_no_date_overlap
            EXCLUDE USING gist (
                room_id WITH =,
                daterange(date_start, date_end, '[)') WITH &&
            );
    END IF;
END
$$;
