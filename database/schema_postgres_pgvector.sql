CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_preferences (
    user_id INT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    preferences_json JSONB NOT NULL,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS trips (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE SET NULL,
    starting_location VARCHAR(255) NOT NULL,
    destination VARCHAR(255) NOT NULL,
    days INT NOT NULL,
    travellers INT NOT NULL,
    total_budget NUMERIC(12, 2) NOT NULL,
    plan_json JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS destinations (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    region_or_country VARCHAR(255),
    metadata_json JSONB DEFAULT '{}'::jsonb
);

CREATE TABLE IF NOT EXISTS transport_options (
    id SERIAL PRIMARY KEY,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    mode VARCHAR(64),
    operator_or_route VARCHAR(255),
    estimated_total_cost NUMERIC(12, 2),
    data_source VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS accommodations (
    id SERIAL PRIMARY KEY,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    name VARCHAR(255),
    category VARCHAR(64),
    area VARCHAR(255),
    estimated_total_cost NUMERIC(12, 2),
    data_source VARCHAR(64)
);

CREATE TABLE IF NOT EXISTS itineraries (
    id SERIAL PRIMARY KEY,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    day_number INT NOT NULL,
    theme VARCHAR(255),
    area_focus VARCHAR(255),
    estimated_day_cost NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS itinerary_items (
    id SERIAL PRIMARY KEY,
    itinerary_id INT REFERENCES itineraries(id) ON DELETE CASCADE,
    time_slot VARCHAR(64),
    place_name VARCHAR(255),
    duration_hours NUMERIC(4, 2),
    estimated_cost NUMERIC(12, 2),
    is_locked BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS budget_breakdowns (
    id SERIAL PRIMARY KEY,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    category VARCHAR(64),
    min_cost NUMERIC(12, 2),
    expected_cost NUMERIC(12, 2),
    max_cost NUMERIC(12, 2)
);

CREATE TABLE IF NOT EXISTS agent_executions (
    id SERIAL PRIMARY KEY,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    step_name VARCHAR(128),
    status VARCHAR(32),
    trace_message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS saved_trips (
    id SERIAL PRIMARY KEY,
    user_id INT REFERENCES users(id) ON DELETE CASCADE,
    trip_id INT REFERENCES trips(id) ON DELETE CASCADE,
    saved_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS travel_knowledge_embeddings (
    id SERIAL PRIMARY KEY,
    source_file VARCHAR(255) NOT NULL,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    embedding vector(768),
    created_at TIMESTAMPTZ DEFAULT NOW()
);