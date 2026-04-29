-- ================================
-- SCHEMA SETUP
-- ================================
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS cache;
CREATE SCHEMA IF NOT EXISTS logs;
CREATE SCHEMA IF NOT EXISTS idempotency;

CREATE EXTENSION IF NOT EXISTS btree_gist;

SET search_path TO core;

-- ================================
-- CORE TABLES
-- ================================

CREATE TABLE users (
    user_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    phone TEXT UNIQUE,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE operators (
    operator_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    contact_number TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE stations (
    station_id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    location TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    operator_id INT REFERENCES operators(operator_id),
    zone TEXT,
    total_points INT DEFAULT 0,
    status TEXT DEFAULT 'ACTIVE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    vehicle_id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(user_id),
    registration_number TEXT UNIQUE NOT NULL,
    vehicle_type TEXT,
    battery_capacity FLOAT CHECK (battery_capacity > 0),
    connector_type TEXT DEFAULT 'Type2',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================
-- CHARGING INFRASTRUCTURE
-- ================================

CREATE TABLE charging_points (
    point_id SERIAL PRIMARY KEY,
    station_id INT NOT NULL REFERENCES stations(station_id) ON DELETE CASCADE,
    connector_type TEXT DEFAULT 'Type2',
    charger_type TEXT DEFAULT 'normal',
    power_rating DOUBLE PRECISION,
    status TEXT DEFAULT 'AVAILABLE',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================
-- RESERVATIONS (CRITICAL LOGIC)
-- ================================

CREATE TABLE reservations (
    reservation_id SERIAL PRIMARY KEY,
    vehicle_id INT NOT NULL REFERENCES vehicles(vehicle_id),
    point_id INT REFERENCES charging_points(point_id),

    status TEXT CHECK (
        status IN (
            'pending','confirmed','charging',
            'completed','cancelled','expired','no_show'
        )
    ) DEFAULT 'pending',

    reserved_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at TIMESTAMP,

    scheduled_start TIMESTAMP,
    scheduled_end TIMESTAMP,

    actual_start TIMESTAMP,
    actual_end TIMESTAMP
);

-- 🚨 CRITICAL: Prevent double booking
ALTER TABLE reservations
ADD CONSTRAINT no_overlap
EXCLUDE USING gist (
    point_id WITH =,
    tsrange(scheduled_start, scheduled_end) WITH &&
)
WHERE (status IN ('confirmed','charging'));

-- ================================
-- CHARGING SESSIONS
-- ================================

CREATE TABLE charging_sessions (
    session_id SERIAL PRIMARY KEY,
    reservation_id INT REFERENCES reservations(reservation_id),
    station_id INT REFERENCES stations(station_id),
    point_id INT REFERENCES charging_points(point_id),
    energy_consumed FLOAT,
    started_at TIMESTAMP,
    ended_at TIMESTAMP,
    cost FLOAT,
    status TEXT
);

-- ================================
-- CACHE (REDIS SYNC SUPPORT)
-- ================================

SET search_path TO cache;

CREATE TABLE station_state_cache (
    station_id INT PRIMARY KEY,
    available_slots INT,
    avg_wait_time FLOAT,
    queue_length INT,
    last_updated TIMESTAMP
);

-- ================================
-- LOGGING
-- ================================

SET search_path TO logs;

CREATE TABLE station_events (
    event_id SERIAL PRIMARY KEY,
    station_id INT,
    point_id INT,
    event_type TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================
-- IDEMPOTENCY
-- ================================

SET search_path TO idempotency;

CREATE TABLE idempotency_keys (
    key TEXT PRIMARY KEY,
    response JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ================================
-- INDEXING (PERFORMANCE)
-- ================================

SET search_path TO core;

CREATE INDEX idx_station_location ON stations(latitude, longitude);
CREATE INDEX idx_points_station ON charging_points(station_id);
CREATE INDEX idx_reservation_point_time 
    ON reservations (point_id, scheduled_start, scheduled_end);
CREATE INDEX idx_vehicle_user ON vehicles(user_id);

-- ================================
-- CORE QUERY (AVAILABILITY CHECK)
-- ================================

-- 🔥 THIS IS YOUR MAIN MATCHING QUERY
-- Used by coordinator before confirming reservation

SELECT *
FROM charging_points cp
WHERE cp.station_id = $1
AND cp.status = 'AVAILABLE'
AND NOT EXISTS (
    SELECT 1
    FROM reservations r
    WHERE r.point_id = cp.point_id
    AND r.scheduled_start < $requested_end
    AND r.scheduled_end > $requested_start
);
