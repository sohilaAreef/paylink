CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY,
    verification_level VARCHAR(16) NOT NULL,
    blocked BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS wallets (
    id UUID PRIMARY KEY,
    owner_id UUID NOT NULL REFERENCES users(id)
);

CREATE TABLE IF NOT EXISTS wallet_ledger (
    id BIGSERIAL PRIMARY KEY,
    wallet_id UUID NOT NULL REFERENCES wallets(id),
    movement VARCHAR(24) NOT NULL,
    amount NUMERIC(18,2) NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS billers (
    id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(128) NOT NULL,
    service_type VARCHAR(32) NOT NULL,
    min_amount NUMERIC(18,2) NOT NULL,
    max_amount NUMERIC(18,2) NOT NULL,
    active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS payments (
    id UUID PRIMARY KEY,
    wallet_id UUID NOT NULL REFERENCES wallets(id),
    biller_id VARCHAR(64) NOT NULL REFERENCES billers(id),
    biller_reference VARCHAR(128),
    amount NUMERIC(18,2) NOT NULL,
    fee NUMERIC(18,2) NOT NULL,
    total NUMERIC(18,2) NOT NULL,
    status VARCHAR(32) NOT NULL
);

CREATE TABLE IF NOT EXISTS payment_state_history (
    id BIGSERIAL PRIMARY KEY,
    payment_id UUID NOT NULL REFERENCES payments(id),
    from_status VARCHAR(32),
    to_status VARCHAR(32) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS idempotency_records (
    idempotency_key VARCHAR(255) PRIMARY KEY,
    payment_id UUID NOT NULL REFERENCES payments(id),
    response JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS commissions (
    id UUID PRIMARY KEY,
    agent_id UUID NOT NULL,
    payment_id UUID NOT NULL REFERENCES payments(id),
    amount NUMERIC(18,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY,
    wallet_id UUID NOT NULL REFERENCES wallets(id),
    channel VARCHAR(16) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(24) NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS reconciliation_reports (
    id UUID PRIMARY KEY,
    biller_id VARCHAR(64) NOT NULL REFERENCES billers(id),
    report_date DATE NOT NULL DEFAULT CURRENT_DATE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS reconciliation_discrepancies (
    id BIGSERIAL PRIMARY KEY,
    report_id UUID NOT NULL REFERENCES reconciliation_reports(id),
    reference VARCHAR(128) NOT NULL,
    discrepancy_type VARCHAR(32) NOT NULL,
    details JSONB NOT NULL
);

CREATE TABLE IF NOT EXISTS settlements (
    id BIGSERIAL PRIMARY KEY,
    biller_id VARCHAR(64) NOT NULL REFERENCES billers(id),
    reference VARCHAR(128) NOT NULL,
    status VARCHAR(32) NOT NULL,
    amount NUMERIC(18,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS audit_log (
    id UUID PRIMARY KEY,
    actor VARCHAR(128) NOT NULL,
    action VARCHAR(64) NOT NULL,
    target VARCHAR(128) NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS blocked_accounts (
    wallet_id UUID PRIMARY KEY REFERENCES wallets(id),
    blocked_until TIMESTAMPTZ NOT NULL,
    reason TEXT
);

CREATE TABLE IF NOT EXISTS fraud_checks (
    id UUID PRIMARY KEY,
    wallet_id UUID NOT NULL REFERENCES wallets(id),
    amount NUMERIC(18,2) NOT NULL,
    allowed BOOLEAN NOT NULL,
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS broker_outbox (
    id UUID PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    payload JSONB NOT NULL,
    published BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
