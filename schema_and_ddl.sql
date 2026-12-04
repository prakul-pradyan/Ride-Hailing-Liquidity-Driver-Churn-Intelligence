-- ==============================================================================
-- HYPERLOCAL RIDE-HAILING LIQUIDITY & DRIVER CHURN ENGINE
-- Relational Data Model & Production DDL (PostgreSQL / Snowflake Compatible)
-- ==============================================================================

-- Create schema namespace if required
CREATE SCHEMA IF NOT EXISTS urban_mobility;
SET search_path TO urban_mobility, public;

-- ------------------------------------------------------------------------------
-- 1. DIMENSION TABLE: dim_drivers
-- Stores driver master profile, onboarding dates, platform tier, and churn status
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS dim_drivers CASCADE;
CREATE TABLE dim_drivers (
    driver_id           VARCHAR(20) NOT NULL PRIMARY KEY,
    name                VARCHAR(100) NOT NULL,
    onboard_date        DATE NOT NULL,
    vehicle_type        VARCHAR(20) NOT NULL CHECK (vehicle_type IN ('Auto', 'Bike', 'Cab')),
    platform_tier       VARCHAR(20) NOT NULL CHECK (platform_tier IN ('Gold', 'Silver', 'Bronze')),
    status              VARCHAR(20) NOT NULL CHECK (status IN ('Active', 'Churned')),
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexing for driver dimension lookups
CREATE INDEX idx_drivers_status_tier ON dim_drivers (status, platform_tier);
CREATE INDEX idx_drivers_vehicle ON dim_drivers (vehicle_type);


-- ------------------------------------------------------------------------------
-- 2. DIMENSION TABLE: dim_hexagons
-- Stores Uber H3 Resolution 8 spatial grid metadata, locality names, and zone types
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS dim_hexagons CASCADE;
CREATE TABLE dim_hexagons (
    h3_hex_id           VARCHAR(20) NOT NULL PRIMARY KEY,
    locality_name       VARCHAR(150) NOT NULL,
    zone_type           VARCHAR(50) NOT NULL,
    latitude            NUMERIC(8, 5) NOT NULL,
    longitude           NUMERIC(8, 5) NOT NULL,
    is_tech_hub         BOOLEAN NOT NULL DEFAULT FALSE,
    is_dry_zone         BOOLEAN NOT NULL DEFAULT FALSE,
    created_at          TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Spatial and zone indices
CREATE INDEX idx_hexagons_zone_type ON dim_hexagons (zone_type);
CREATE INDEX idx_hexagons_tech_hub ON dim_hexagons (is_tech_hub);


-- ------------------------------------------------------------------------------
-- 3. FACT TABLE: fct_ride_requests (Full Lifecycle Event Stream Funnel)
-- Partitioned by request_timestamp date for optimized range scanning
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS fct_ride_requests CASCADE;
CREATE TABLE fct_ride_requests (
    request_id          VARCHAR(30) NOT NULL,
    rider_id            VARCHAR(30) NOT NULL,
    driver_id           VARCHAR(20), -- Nullable if cancelled prior to assignment
    request_timestamp   TIMESTAMP NOT NULL,
    pickup_h3           VARCHAR(20) NOT NULL,
    drop_h3             VARCHAR(20) NOT NULL,
    event_status        VARCHAR(30) NOT NULL CHECK (
                            event_status IN (
                                'SEARCHED',
                                'QUOTE_VIEWED',
                                'BROADCASTED',
                                'ACCEPTED',
                                'CANCELLED_RIDER',
                                'CANCELLED_DRIVER',
                                'COMPLETED'
                            )
                        ),
    estimated_fare      NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    surge_multiplier    NUMERIC(4, 2) NOT NULL DEFAULT 1.00,
    tip_amount          NUMERIC(8, 2) NOT NULL DEFAULT 0.00,
    cancel_reason       VARCHAR(50),
    trip_distance_km    NUMERIC(6, 2) NOT NULL,
    trip_duration_min   NUMERIC(6, 2) NOT NULL,
    CONSTRAINT pk_fct_ride_requests PRIMARY KEY (request_id, request_timestamp),
    CONSTRAINT fk_ride_driver FOREIGN KEY (driver_id) REFERENCES dim_drivers (driver_id),
    CONSTRAINT fk_ride_pickup_h3 FOREIGN KEY (pickup_h3) REFERENCES dim_hexagons (h3_hex_id),
    CONSTRAINT fk_ride_drop_h3 FOREIGN KEY (drop_h3) REFERENCES dim_hexagons (h3_hex_id)
) PARTITION BY RANGE (request_timestamp);

-- Example partition table definitions for 30-day window
CREATE TABLE fct_ride_requests_2026_08 PARTITION OF fct_ride_requests
    FOR VALUES FROM ('2026-08-01 00:00:00') TO ('2026-09-01 00:00:00');

-- High-performance analytical indices
CREATE INDEX idx_ride_timestamp ON fct_ride_requests (request_timestamp);
CREATE INDEX idx_ride_pickup_status ON fct_ride_requests (pickup_h3, event_status, request_timestamp);
CREATE INDEX idx_ride_driver_status ON fct_ride_requests (driver_id, event_status, request_timestamp);
CREATE INDEX idx_ride_surge ON fct_ride_requests (surge_multiplier) WHERE surge_multiplier > 1.0;


-- ------------------------------------------------------------------------------
-- 4. FACT TABLE: fct_driver_daily_logs
-- Stores driver daily online hours, accepted/completed trips, earnings & costs
-- ------------------------------------------------------------------------------
DROP TABLE IF EXISTS fct_driver_daily_logs CASCADE;
CREATE TABLE fct_driver_daily_logs (
    driver_id           VARCHAR(20) NOT NULL,
    log_date            DATE NOT NULL,
    hours_online        NUMERIC(4, 1) NOT NULL DEFAULT 0.0,
    rides_accepted      INT NOT NULL DEFAULT 0,
    rides_completed     INT NOT NULL DEFAULT 0,
    gross_earnings      NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    fuel_deadhead_cost  NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    platform_fee_or_sub NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    net_earnings        NUMERIC(10, 2) GENERATED ALWAYS AS (gross_earnings - fuel_deadhead_cost - platform_fee_or_sub) STORED,
    CONSTRAINT pk_driver_daily_logs PRIMARY KEY (driver_id, log_date),
    CONSTRAINT fk_log_driver FOREIGN KEY (driver_id) REFERENCES dim_drivers (driver_id)
);

-- Indices for retention and churn cohort queries
CREATE INDEX idx_logs_driver_date ON fct_driver_daily_logs (driver_id, log_date DESC);
CREATE INDEX idx_logs_date ON fct_driver_daily_logs (log_date);

-- Analytical View for PostGIS / GeoJSON mapping if spatial extensions are used
CREATE OR REPLACE VIEW v_hexagon_liquidity_summary AS
SELECT 
    h.h3_hex_id,
    h.locality_name,
    h.zone_type,
    h.latitude,
    h.longitude,
    COUNT(r.request_id) AS total_requests,
    COUNT(CASE WHEN r.event_status = 'COMPLETED' THEN 1 END) AS completed_requests,
    ROUND(
        COUNT(CASE WHEN r.event_status = 'COMPLETED' THEN 1 END)::NUMERIC / 
        NULLIF(COUNT(r.request_id), 0) * 100, 2
    ) AS fulfillment_rate_pct,
    AVG(r.surge_multiplier) AS avg_surge_multiplier
FROM dim_hexagons h
LEFT JOIN fct_ride_requests r ON h.h3_hex_id = r.pickup_h3
GROUP BY h.h3_hex_id, h.locality_name, h.zone_type, h.latitude, h.longitude;
