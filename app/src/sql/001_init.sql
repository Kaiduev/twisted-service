CREATE TABLE IF NOT EXISTS configurations (
    id SERIAL PRIMARY KEY,
    service TEXT NOT NULL,
    version INTEGER NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    UNIQUE(service, version)
);

CREATE INDEX IF NOT EXISTS idx_configurations_service_created_at
    ON configurations(service, created_at DESC);
