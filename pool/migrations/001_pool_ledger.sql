-- BITFORGE pool ledger schema, migration 001.
-- All monetary amounts are integer satoshis. Never store BTC amounts as floating point.

CREATE TABLE IF NOT EXISTS pool_workers (
    worker_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pool_id TEXT NOT NULL,
    payout_address TEXT NOT NULL,
    worker_name TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'active'
        CHECK (status IN ('active', 'disabled', 'banned')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_seen_at TIMESTAMPTZ,
    UNIQUE (pool_id, payout_address, worker_name)
);

CREATE TABLE IF NOT EXISTS mining_sessions (
    session_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    worker_id UUID NOT NULL REFERENCES pool_workers(worker_id),
    stratum_session_id TEXT NOT NULL UNIQUE,
    protocol TEXT NOT NULL CHECK (protocol IN ('stratum-v1', 'stratum-v2')),
    client_agent TEXT,
    remote_ip INET,
    authorized_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    disconnected_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS mining_sessions_worker_active_idx
    ON mining_sessions(worker_id, authorized_at DESC)
    WHERE disconnected_at IS NULL;

CREATE TABLE IF NOT EXISTS mining_shares (
    share_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES mining_sessions(session_id),
    worker_id UUID NOT NULL REFERENCES pool_workers(worker_id),
    job_id TEXT NOT NULL,
    extranonce2 BYTEA NOT NULL,
    ntime BIGINT NOT NULL CHECK (ntime >= 0),
    nonce BIGINT NOT NULL CHECK (nonce >= 0),
    assigned_difficulty NUMERIC(38, 12) NOT NULL CHECK (assigned_difficulty > 0),
    accepted BOOLEAN NOT NULL,
    reject_reason TEXT,
    share_hash BYTEA,
    is_block_candidate BOOLEAN NOT NULL DEFAULT FALSE,
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CHECK ((accepted AND reject_reason IS NULL) OR (NOT accepted)),
    UNIQUE (session_id, job_id, extranonce2, ntime, nonce)
);

CREATE INDEX IF NOT EXISTS mining_shares_worker_time_idx
    ON mining_shares(worker_id, submitted_at DESC);
CREATE INDEX IF NOT EXISTS mining_shares_accepted_time_idx
    ON mining_shares(submitted_at DESC)
    WHERE accepted;

CREATE TABLE IF NOT EXISTS pool_blocks (
    block_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    block_hash BYTEA NOT NULL UNIQUE,
    height BIGINT NOT NULL CHECK (height > 0),
    reward_sats BIGINT NOT NULL CHECK (reward_sats >= 0),
    transaction_fees_sats BIGINT NOT NULL DEFAULT 0
        CHECK (transaction_fees_sats >= 0),
    status TEXT NOT NULL DEFAULT 'candidate'
        CHECK (status IN ('candidate', 'submitted', 'pending', 'mature', 'orphaned', 'rejected')),
    found_by_worker UUID REFERENCES pool_workers(worker_id),
    found_share_id UUID REFERENCES mining_shares(share_id),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    confirmed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS pool_blocks_status_height_idx
    ON pool_blocks(status, height DESC);

CREATE TABLE IF NOT EXISTS miner_ledger (
    ledger_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    worker_id UUID REFERENCES pool_workers(worker_id),
    event_type TEXT NOT NULL
        CHECK (event_type IN ('block_reward', 'transaction_fee_reward', 'pool_fee',
                              'payout_debit', 'payout_reversal', 'adjustment')),
    amount_sats BIGINT NOT NULL CHECK (amount_sats <> 0),
    source_type TEXT NOT NULL,
    source_id TEXT NOT NULL,
    idempotency_key TEXT NOT NULL UNIQUE,
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS miner_ledger_worker_time_idx
    ON miner_ledger(worker_id, created_at DESC);
CREATE INDEX IF NOT EXISTS miner_ledger_source_idx
    ON miner_ledger(source_type, source_id);

CREATE TABLE IF NOT EXISTS payout_batches (
    payout_batch_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    status TEXT NOT NULL DEFAULT 'draft'
        CHECK (status IN ('draft', 'approved', 'signing', 'broadcast',
                          'confirmed', 'failed', 'cancelled')),
    total_sats BIGINT NOT NULL CHECK (total_sats > 0),
    fee_sats BIGINT NOT NULL DEFAULT 0 CHECK (fee_sats >= 0),
    transaction_id TEXT UNIQUE,
    idempotency_key TEXT NOT NULL UNIQUE,
    approved_by TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    broadcast_at TIMESTAMPTZ,
    confirmed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS payout_items (
    payout_item_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    payout_batch_id UUID NOT NULL REFERENCES payout_batches(payout_batch_id),
    worker_id UUID NOT NULL REFERENCES pool_workers(worker_id),
    payout_address TEXT NOT NULL,
    amount_sats BIGINT NOT NULL CHECK (amount_sats > 0),
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'signed', 'broadcast', 'confirmed', 'failed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (payout_batch_id, worker_id)
);

CREATE INDEX IF NOT EXISTS payout_items_worker_status_idx
    ON payout_items(worker_id, status);

CREATE TABLE IF NOT EXISTS schema_migrations (
    version TEXT PRIMARY KEY,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO schema_migrations(version)
VALUES ('001_pool_ledger')
ON CONFLICT (version) DO NOTHING;
