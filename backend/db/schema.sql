-- OVERRIDE Database Schema (Supabase Postgres)
-- Row Level Security is enabled on every table with no policies for anon or authenticated.
-- Only the FastAPI backend connects using server-side credentials.

-- 1. Identity
CREATE TABLE IF NOT EXISTS profiles (
    id uuid PRIMARY KEY,
    full_name text NOT NULL,
    role text NOT NULL CHECK (role IN ('operations_manager', 'viewer')),
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 2. Operational tables (simulated)
CREATE TABLE IF NOT EXISTS warehouses (
    id text PRIMARY KEY,
    name text NOT NULL,
    city text NOT NULL,
    lat double precision NOT NULL,
    lng double precision NOT NULL
);

CREATE TABLE IF NOT EXISTS products (
    id text PRIMARY KEY,
    name text NOT NULL,
    unit text NOT NULL
);

CREATE TABLE IF NOT EXISTS inventory_records (
    warehouse_id text NOT NULL REFERENCES warehouses(id),
    product_id text NOT NULL REFERENCES products(id),
    on_hand integer NOT NULL CHECK (on_hand >= 0),
    reserved integer NOT NULL CHECK (reserved >= 0),
    blocked integer NOT NULL CHECK (blocked >= 0),
    last_verified_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (warehouse_id, product_id),
    CHECK (reserved + blocked <= on_hand)
);

CREATE TABLE IF NOT EXISTS customers (
    id text PRIMARY KEY,
    name text NOT NULL,
    priority integer NOT NULL DEFAULT 1,
    lat double precision NOT NULL,
    lng double precision NOT NULL
);

CREATE TABLE IF NOT EXISTS shipments (
    id text PRIMARY KEY,
    product_id text NOT NULL REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    origin_name text NOT NULL,
    origin_lat double precision NOT NULL,
    origin_lng double precision NOT NULL,
    destination_warehouse_id text NOT NULL REFERENCES warehouses(id),
    status text NOT NULL CHECK (status IN ('in_transit', 'delayed', 'received')),
    original_eta date NOT NULL,
    current_eta date NOT NULL,
    delay_reason text,
    position_lat double precision,
    position_lng double precision
);

CREATE TABLE IF NOT EXISTS customer_orders (
    id text PRIMARY KEY,
    customer_id text NOT NULL REFERENCES customers(id),
    product_id text NOT NULL REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    fulfilment_warehouse_id text NOT NULL REFERENCES warehouses(id),
    depends_on_shipment_id text REFERENCES shipments(id),
    due_date date NOT NULL,
    promised_date date NOT NULL,
    status text NOT NULL CHECK (status IN ('pending', 'at_risk', 'allocated', 'delayed', 'fulfilled'))
);

CREATE TABLE IF NOT EXISTS vehicles (
    id text PRIMARY KEY,
    type text NOT NULL,
    capacity_units integer NOT NULL CHECK (capacity_units > 0),
    home_warehouse_id text NOT NULL REFERENCES warehouses(id),
    status text NOT NULL CHECK (status IN ('idle', 'assigned', 'in_transit'))
);

CREATE TABLE IF NOT EXISTS parcels (
    id text PRIMARY KEY,
    description text NOT NULL DEFAULT '',
    product_id text REFERENCES products(id),
    quantity integer NOT NULL DEFAULT 1 CHECK (quantity > 0),
    transport_mode text NOT NULL CHECK (transport_mode IN ('road', 'rail', 'air', 'sea')),
    status text NOT NULL DEFAULT 'in_transit' CHECK (status IN ('in_transit', 'delayed', 'at_hub', 'delivered')),
    origin_name text NOT NULL DEFAULT '',
    origin_lat double precision NOT NULL DEFAULT 0,
    origin_lng double precision NOT NULL DEFAULT 0,
    destination_name text NOT NULL DEFAULT '',
    destination_lat double precision NOT NULL DEFAULT 0,
    destination_lng double precision NOT NULL DEFAULT 0,
    current_location_name text NOT NULL,
    position_lat double precision NOT NULL,
    position_lng double precision NOT NULL,
    vehicle_id text REFERENCES vehicles(id),
    shipment_id text REFERENCES shipments(id),
    eta text NOT NULL DEFAULT '',
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS transfer_lanes (
    id text PRIMARY KEY,
    from_warehouse_id text NOT NULL REFERENCES warehouses(id),
    to_warehouse_id text NOT NULL REFERENCES warehouses(id),
    cost_per_unit numeric(12, 2) NOT NULL CHECK (cost_per_unit >= 0),
    transit_days integer NOT NULL CHECK (transit_days >= 0),
    distance_km integer NOT NULL CHECK (distance_km >= 0),
    UNIQUE (from_warehouse_id, to_warehouse_id)
);

-- 3. Task & collaboration tables
CREATE TABLE IF NOT EXISTS tasks (
    id uuid PRIMARY KEY,
    title text NOT NULL,
    goal text NOT NULL,
    subject_shipment_id text NOT NULL REFERENCES shipments(id),
    mode text NOT NULL CHECK (mode IN ('collaborative', 'baseline', 'baseline_info')),
    status text NOT NULL CHECK (status IN (
        'active', 'awaiting_human', 'awaiting_approval',
        'paused', 'executing', 'completed', 'cancelled', 'failed'
    )),
    revision integer NOT NULL DEFAULT 1,
    active_run_id uuid,
    investigation_complete boolean NOT NULL DEFAULT false,
    created_by uuid NOT NULL REFERENCES profiles(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS task_constraints (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    type text NOT NULL CHECK (type IN (
        'reserve_stock', 'allow_transfer', 'transport_budget',
        'exclude_warehouse', 'customer_priority'
    )),
    params jsonb NOT NULL,
    status text NOT NULL CHECK (status IN ('active', 'removed')),
    source text NOT NULL CHECK (source IN ('human_direct', 'human_message', 'question_answer')),
    source_text text,
    added_at_revision integer NOT NULL,
    removed_at_revision integer,
    created_by uuid NOT NULL REFERENCES profiles(id),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS agent_runs (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    kind text NOT NULL CHECK (kind IN ('investigate', 'replan')),
    base_revision integer NOT NULL,
    status text NOT NULL CHECK (status IN ('running', 'completed', 'superseded', 'cancelled', 'failed')),
    trigger jsonb NOT NULL DEFAULT '{}'::jsonb,
    agent_mode text NOT NULL CHECK (agent_mode IN ('llm', 'scripted')),
    error text,
    started_at timestamptz NOT NULL DEFAULT now(),
    ended_at timestamptz
);

CREATE TABLE IF NOT EXISTS agent_activities (
    id uuid PRIMARY KEY,
    run_id uuid NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    tool text NOT NULL,
    input jsonb NOT NULL DEFAULT '{}'::jsonb,
    result jsonb,
    summary text,
    status text NOT NULL CHECK (status IN ('running', 'completed', 'discarded', 'failed')),
    started_at timestamptz NOT NULL DEFAULT now(),
    ended_at timestamptz
);

CREATE TABLE IF NOT EXISTS agent_questions (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    run_id uuid NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    kind text NOT NULL,
    prompt text NOT NULL,
    choices jsonb NOT NULL,
    status text NOT NULL CHECK (status IN ('open', 'answered', 'superseded')),
    answer jsonb,
    answered_by uuid REFERENCES profiles(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    answered_at timestamptz
);

CREATE TABLE IF NOT EXISTS plan_versions (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    version integer NOT NULL,
    task_revision integer NOT NULL,
    run_id uuid NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    constraint_ids jsonb NOT NULL DEFAULT '[]'::jsonb,
    result jsonb NOT NULL,
    explanation text NOT NULL,
    explanation_source text NOT NULL CHECK (explanation_source IN ('llm', 'template')),
    changes jsonb,
    rejected_options jsonb NOT NULL DEFAULT '[]'::jsonb,
    status text NOT NULL CHECK (status IN ('current', 'superseded')),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS approvals (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    plan_version_id uuid NOT NULL REFERENCES plan_versions(id) ON DELETE CASCADE,
    option_id text NOT NULL,
    task_revision integer NOT NULL,
    proposed_actions jsonb NOT NULL,
    payload_hash text NOT NULL,
    status text NOT NULL CHECK (status IN ('pending', 'approved', 'rejected', 'invalidated')),
    requested_by uuid NOT NULL REFERENCES profiles(id),
    decided_by uuid REFERENCES profiles(id),
    decision_reason text,
    created_at timestamptz NOT NULL DEFAULT now(),
    decided_at timestamptz
);

CREATE TABLE IF NOT EXISTS stock_transfers (
    id uuid PRIMARY KEY,
    lane_id text NOT NULL REFERENCES transfer_lanes(id),
    product_id text NOT NULL REFERENCES products(id),
    quantity integer NOT NULL CHECK (quantity > 0),
    cost numeric(12, 2) NOT NULL CHECK (cost >= 0),
    vehicle_id text REFERENCES vehicles(id),
    status text NOT NULL CHECK (status IN ('in_transit', 'received')),
    eta date NOT NULL,
    approval_id uuid NOT NULL REFERENCES approvals(id),
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS order_allocations (
    id uuid PRIMARY KEY,
    order_id text NOT NULL REFERENCES customer_orders(id),
    source_type text NOT NULL CHECK (source_type IN ('on_hand', 'transfer', 'shipment')),
    source_ref text NOT NULL,
    quantity integer NOT NULL CHECK (quantity > 0),
    approval_id uuid NOT NULL REFERENCES approvals(id)
);

CREATE TABLE IF NOT EXISTS action_executions (
    id uuid PRIMARY KEY,
    approval_id uuid NOT NULL REFERENCES approvals(id) ON DELETE CASCADE,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    action_type text NOT NULL CHECK (action_type IN ('create_stock_transfer', 'allocate_order', 'reschedule_order')),
    payload jsonb NOT NULL,
    before_state jsonb NOT NULL,
    after_state jsonb NOT NULL,
    status text NOT NULL CHECK (status IN ('executed', 'failed')),
    executed_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS task_events (
    id uuid PRIMARY KEY,
    task_id uuid NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
    seq integer NOT NULL,
    type text NOT NULL,
    actor text NOT NULL CHECK (actor IN ('human', 'agent', 'system')),
    actor_id uuid REFERENCES profiles(id),
    revision integer NOT NULL,
    run_id uuid,
    payload jsonb NOT NULL DEFAULT '{}'::jsonb,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- 4. Indexes
CREATE UNIQUE INDEX IF NOT EXISTS idx_task_events_task_seq ON task_events (task_id, seq);
CREATE UNIQUE INDEX IF NOT EXISTS idx_plan_versions_task_version ON plan_versions (task_id, version);
CREATE INDEX IF NOT EXISTS idx_agent_activities_task_status ON agent_activities (task_id, status);
CREATE INDEX IF NOT EXISTS idx_task_constraints_task_status ON task_constraints (task_id, status);
CREATE UNIQUE INDEX IF NOT EXISTS idx_approvals_pending_task ON approvals (task_id) WHERE status = 'pending';
CREATE INDEX IF NOT EXISTS idx_parcels_mode_status ON parcels (transport_mode, status);

-- 5. Row Level Security (enabled on every table, no client policies)
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE warehouses ENABLE ROW LEVEL SECURITY;
ALTER TABLE products ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE customers ENABLE ROW LEVEL SECURITY;
ALTER TABLE shipments ENABLE ROW LEVEL SECURITY;
ALTER TABLE customer_orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE vehicles ENABLE ROW LEVEL SECURITY;
ALTER TABLE parcels ENABLE ROW LEVEL SECURITY;
ALTER TABLE transfer_lanes ENABLE ROW LEVEL SECURITY;
ALTER TABLE stock_transfers ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_allocations ENABLE ROW LEVEL SECURITY;
ALTER TABLE tasks ENABLE ROW LEVEL SECURITY;
ALTER TABLE task_constraints ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_runs ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_activities ENABLE ROW LEVEL SECURITY;
ALTER TABLE agent_questions ENABLE ROW LEVEL SECURITY;
ALTER TABLE plan_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE approvals ENABLE ROW LEVEL SECURITY;
ALTER TABLE action_executions ENABLE ROW LEVEL SECURITY;
ALTER TABLE task_events ENABLE ROW LEVEL SECURITY;
