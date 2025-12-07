-- Migration 005: Create schedules table for bus schedule scraping
-- Iteration 2: Automated schedule parsing from busfor.by

-- Create schedules table
CREATE TABLE IF NOT EXISTS schedules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),

    -- Carrier reference
    carrier_id UUID REFERENCES carriers(id) ON DELETE SET NULL,

    -- Route information
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,

    -- Timing (always UTC)
    departure_time_utc TIMESTAMP WITHOUT TIME ZONE NOT NULL,
    arrival_time_utc TIMESTAMP WITHOUT TIME ZONE,

    -- Pricing
    price DECIMAL(10,2),
    currency TEXT DEFAULT 'BYN',

    -- External reference (from scraping source)
    external_id TEXT,
    source TEXT NOT NULL DEFAULT 'busfor',  -- busfor, flixbus, ecolines, etc.

    -- Metadata
    active BOOLEAN DEFAULT true,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT (NOW() AT TIME ZONE 'UTC'),
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT (NOW() AT TIME ZONE 'UTC'),

    -- Prevent duplicates
    UNIQUE(carrier_id, external_id, departure_time_utc, source)
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_schedules_carrier ON schedules(carrier_id);
CREATE INDEX IF NOT EXISTS idx_schedules_route ON schedules(origin, destination);
CREATE INDEX IF NOT EXISTS idx_schedules_departure ON schedules(departure_time_utc);
CREATE INDEX IF NOT EXISTS idx_schedules_active ON schedules(active) WHERE active = true;
CREATE INDEX IF NOT EXISTS idx_schedules_source ON schedules(source);

-- Composite index for common queries
CREATE INDEX IF NOT EXISTS idx_schedules_route_date
    ON schedules(origin, destination, departure_time_utc)
    WHERE active = true;

-- Add Busfor as a carrier if not exists
INSERT INTO carriers (name) VALUES ('Busfor')
ON CONFLICT (name) DO NOTHING;

-- Comment
COMMENT ON TABLE schedules IS 'Scraped bus schedules from various sources (busfor.by, etc.)';
COMMENT ON COLUMN schedules.departure_time_utc IS 'Departure time in UTC (converted from source timezone)';
COMMENT ON COLUMN schedules.external_id IS 'ID from external source (e.g. busfor trip ID)';
COMMENT ON COLUMN schedules.source IS 'Data source: busfor, flixbus, ecolines, etc.';
