-- TimescaleDB Schema for High-Frequency Telemetry

-- Ensure the TimescaleDB extension is enabled
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Create the standard table structure
CREATE TABLE IF NOT EXISTS machine_telemetry (
    time TIMESTAMPTZ NOT NULL,
    machine_id VARCHAR(50) NOT NULL,
    batch_id VARCHAR(50),
    temperature DOUBLE PRECISION,
    spindle_speed DOUBLE PRECISION,
    vibration DOUBLE PRECISION,
    pressure DOUBLE PRECISION,
    humidity DOUBLE PRECISION,
    motor_current DOUBLE PRECISION,
    coolant_flow DOUBLE PRECISION,
    status VARCHAR(20)
);

-- Convert to a hypertable partitioned by time
-- chunk_time_interval can be adjusted based on ingestion rate, here 1 day is a good default
SELECT create_hypertable(
    'machine_telemetry', 
    'time', 
    chunk_time_interval => INTERVAL '1 day',
    if_not_exists => TRUE
);

-- Index on machine_id to speed up time-window joins and specific machine queries
CREATE INDEX IF NOT EXISTS idx_machine_telemetry_machine_time 
    ON machine_telemetry (machine_id, time DESC);
