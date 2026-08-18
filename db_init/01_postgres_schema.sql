-- PostgreSQL Schema for Batch Quality Records

CREATE TABLE IF NOT EXISTS machines (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    model VARCHAR(255),
    location VARCHAR(255),
    installed_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS production_batches (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    machine_id UUID NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
    batch_number VARCHAR(100) NOT NULL UNIQUE,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ,
    total_processed INT DEFAULT 0,
    total_passed INT DEFAULT 0,
    total_defects INT DEFAULT 0,
    status VARCHAR(50) DEFAULT 'IN_PROGRESS'
);

CREATE TABLE IF NOT EXISTS defect_records (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    batch_id UUID NOT NULL REFERENCES production_batches(id) ON DELETE CASCADE,
    detected_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    defect_type VARCHAR(100) NOT NULL,
    severity VARCHAR(50) NOT NULL,
    notes TEXT
);

-- Indexing for typical lookups
CREATE INDEX idx_production_batches_machine ON production_batches(machine_id);
CREATE INDEX idx_defect_records_batch ON defect_records(batch_id);
