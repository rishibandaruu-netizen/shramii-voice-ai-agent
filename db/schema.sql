-- PostgreSQL schema. Structured, relational, constraint-heavy data.
CREATE TABLE technicians (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, skills TEXT[] NOT NULL
);
CREATE TABLE customers (
    id TEXT PRIMARY KEY, name TEXT NOT NULL, phone TEXT,
    opt_out BOOLEAN NOT NULL DEFAULT FALSE  -- test case 8: never call again
);
CREATE TABLE visits (
    id TEXT PRIMARY KEY,
    customer_id TEXT REFERENCES customers(id),
    appliance TEXT NOT NULL, area TEXT,
    technician_id TEXT REFERENCES technicians(id),
    slot_start TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL DEFAULT 'booked'  -- booked|confirmed|cancelled|reschedule|urgent
);
CREATE TABLE waiting_list (
    customer_id TEXT PRIMARY KEY REFERENCES customers(id),
    appliance TEXT NOT NULL, priority INT NOT NULL,
    preferred_slots TEXT[] NOT NULL
);
CREATE TABLE call_responses (  -- every response saved, incl. wrong key / no answer
    id BIGSERIAL PRIMARY KEY,
    visit_id TEXT REFERENCES visits(id),
    key_pressed TEXT, status TEXT NOT NULL,
    transcript TEXT, created_at TIMESTAMPTZ DEFAULT now()
);
CREATE TABLE final_schedule (
    technician_id TEXT REFERENCES technicians(id),
    slot_start TIMESTAMPTZ NOT NULL,
    visit_id TEXT, customer TEXT, reason TEXT,
    -- THE double-booking guard: same technician + same slot can exist once.
    UNIQUE (technician_id, slot_start)
);
