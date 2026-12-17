-- Fictional sample data for local development.
-- Run database/schema.sql first.
-- Safe to run again: existing natural keys and fixed ids are left as they are.
-- No login secrets, API credentials or real accounts.

\set ON_ERROR_STOP on

BEGIN;

INSERT INTO organisations (id, name, created_at, updated_at)
VALUES
    (
        '10000000-0000-4000-8000-000000000001',
        'Northwind Labs',
        TIMESTAMPTZ '2026-03-01 09:00:00+00',
        TIMESTAMPTZ '2026-03-01 09:00:00+00'
    ),
    (
        '10000000-0000-4000-8000-000000000002',
        'Harbor Analytics',
        TIMESTAMPTZ '2026-03-01 09:05:00+00',
        TIMESTAMPTZ '2026-03-01 09:05:00+00'
    )
ON CONFLICT (name) DO NOTHING;

INSERT INTO teams (id, organisation_id, name, created_at, updated_at)
VALUES
    (
        '20000000-0000-4000-8000-000000000001',
        '10000000-0000-4000-8000-000000000001',
        'Platform',
        TIMESTAMPTZ '2026-03-01 09:10:00+00',
        TIMESTAMPTZ '2026-03-01 09:10:00+00'
    ),
    (
        '20000000-0000-4000-8000-000000000002',
        '10000000-0000-4000-8000-000000000001',
        'Applied Research',
        TIMESTAMPTZ '2026-03-01 09:11:00+00',
        TIMESTAMPTZ '2026-03-01 09:11:00+00'
    ),
    (
        '20000000-0000-4000-8000-000000000003',
        '10000000-0000-4000-8000-000000000002',
        'Knowledge',
        TIMESTAMPTZ '2026-03-01 09:12:00+00',
        TIMESTAMPTZ '2026-03-01 09:12:00+00'
    )
ON CONFLICT (organisation_id, name) DO NOTHING;

INSERT INTO users (
    id,
    email,
    display_name,
    is_application_admin,
    created_at,
    updated_at
)
VALUES
    (
        '30000000-0000-4000-8000-000000000001',
        'avery.quinn@example.com',
        'Avery Quinn',
        true,
        TIMESTAMPTZ '2026-03-01 09:20:00+00',
        TIMESTAMPTZ '2026-03-01 09:20:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        'morgan.lee@example.com',
        'Morgan Lee',
        false,
        TIMESTAMPTZ '2026-03-01 09:21:00+00',
        TIMESTAMPTZ '2026-03-01 09:21:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000003',
        'riley.chen@example.com',
        'Riley Chen',
        false,
        TIMESTAMPTZ '2026-03-01 09:22:00+00',
        TIMESTAMPTZ '2026-03-01 09:22:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000004',
        'sam.patel@example.com',
        'Sam Patel',
        false,
        TIMESTAMPTZ '2026-03-01 09:23:00+00',
        TIMESTAMPTZ '2026-03-01 09:23:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000005',
        'jordan.blake@example.com',
        'Jordan Blake',
        false,
        TIMESTAMPTZ '2026-03-01 09:24:00+00',
        TIMESTAMPTZ '2026-03-01 09:24:00+00'
    )
ON CONFLICT (email) DO NOTHING;

-- Avery is an application admin and a Platform manager.
-- Morgan manages Applied Research and is only a member of Platform.
INSERT INTO team_memberships (user_id, team_id, role, created_at, updated_at)
VALUES
    (
        '30000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'manager',
        TIMESTAMPTZ '2026-03-01 09:30:00+00',
        TIMESTAMPTZ '2026-03-01 09:30:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000002',
        'manager',
        TIMESTAMPTZ '2026-03-01 09:31:00+00',
        TIMESTAMPTZ '2026-03-01 09:31:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        'member',
        TIMESTAMPTZ '2026-03-01 09:32:00+00',
        TIMESTAMPTZ '2026-03-01 09:32:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000003',
        '20000000-0000-4000-8000-000000000001',
        'member',
        TIMESTAMPTZ '2026-03-01 09:33:00+00',
        TIMESTAMPTZ '2026-03-01 09:33:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000004',
        '20000000-0000-4000-8000-000000000003',
        'manager',
        TIMESTAMPTZ '2026-03-01 09:34:00+00',
        TIMESTAMPTZ '2026-03-01 09:34:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000005',
        '20000000-0000-4000-8000-000000000003',
        'member',
        TIMESTAMPTZ '2026-03-01 09:35:00+00',
        TIMESTAMPTZ '2026-03-01 09:35:00+00'
    )
ON CONFLICT (user_id, team_id) DO NOTHING;

-- source_key is the value Day 1 collectors already validate:
-- GitHub owner, Hugging Face search, Stack Exchange tag.
INSERT INTO monitored_sources (
    id,
    team_id,
    provider,
    source_key,
    enabled,
    created_at,
    updated_at
)
VALUES
    (
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'github',
        'pytorch',
        true,
        TIMESTAMPTZ '2026-03-01 10:00:00+00',
        TIMESTAMPTZ '2026-03-01 10:00:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        'huggingface',
        'bert',
        true,
        TIMESTAMPTZ '2026-03-01 10:01:00+00',
        TIMESTAMPTZ '2026-03-01 10:01:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000003',
        '20000000-0000-4000-8000-000000000001',
        'stackexchange',
        'pytorch',
        true,
        TIMESTAMPTZ '2026-03-01 10:02:00+00',
        TIMESTAMPTZ '2026-03-01 10:02:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000004',
        '20000000-0000-4000-8000-000000000002',
        'github',
        'huggingface',
        true,
        TIMESTAMPTZ '2026-03-01 10:03:00+00',
        TIMESTAMPTZ '2026-03-01 10:03:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000005',
        '20000000-0000-4000-8000-000000000002',
        'huggingface',
        'transformers',
        true,
        TIMESTAMPTZ '2026-03-01 10:04:00+00',
        TIMESTAMPTZ '2026-03-01 10:04:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000006',
        '20000000-0000-4000-8000-000000000003',
        'stackexchange',
        'pandas',
        true,
        TIMESTAMPTZ '2026-03-01 10:05:00+00',
        TIMESTAMPTZ '2026-03-01 10:05:00+00'
    ),
    (
        '40000000-0000-4000-8000-000000000007',
        '20000000-0000-4000-8000-000000000003',
        'github',
        'microsoft',
        true,
        TIMESTAMPTZ '2026-03-01 10:06:00+00',
        TIMESTAMPTZ '2026-03-01 10:06:00+00'
    )
ON CONFLICT (team_id, provider, source_key) DO NOTHING;

INSERT INTO user_watchlists (user_id, monitored_source_id, team_id, created_at)
VALUES
    (
        '30000000-0000-4000-8000-000000000003',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        TIMESTAMPTZ '2026-03-01 11:00:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000003',
        '40000000-0000-4000-8000-000000000003',
        '20000000-0000-4000-8000-000000000001',
        TIMESTAMPTZ '2026-03-01 11:01:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000001',
        '40000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        TIMESTAMPTZ '2026-03-01 11:02:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        '40000000-0000-4000-8000-000000000005',
        '20000000-0000-4000-8000-000000000002',
        TIMESTAMPTZ '2026-03-01 11:03:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000002',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        TIMESTAMPTZ '2026-03-01 11:04:00+00'
    ),
    (
        '30000000-0000-4000-8000-000000000005',
        '40000000-0000-4000-8000-000000000006',
        '20000000-0000-4000-8000-000000000003',
        TIMESTAMPTZ '2026-03-01 11:05:00+00'
    )
ON CONFLICT (user_id, monitored_source_id) DO NOTHING;

INSERT INTO collection_runs (
    id,
    monitored_source_id,
    team_id,
    status,
    started_at,
    finished_at,
    error_type,
    created_at,
    updated_at
)
VALUES
    (
        '50000000-0000-4000-8000-000000000001',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'success',
        TIMESTAMPTZ '2026-03-01 12:00:00+00',
        TIMESTAMPTZ '2026-03-01 12:05:00+00',
        NULL,
        TIMESTAMPTZ '2026-03-01 12:00:00+00',
        TIMESTAMPTZ '2026-03-01 12:05:00+00'
    ),
    (
        '50000000-0000-4000-8000-000000000002',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'success',
        TIMESTAMPTZ '2026-03-08 12:00:00+00',
        TIMESTAMPTZ '2026-03-08 12:04:00+00',
        NULL,
        TIMESTAMPTZ '2026-03-08 12:00:00+00',
        TIMESTAMPTZ '2026-03-08 12:04:00+00'
    ),
    (
        '50000000-0000-4000-8000-000000000003',
        '40000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        'success',
        TIMESTAMPTZ '2026-03-02 10:00:00+00',
        TIMESTAMPTZ '2026-03-02 10:02:00+00',
        NULL,
        TIMESTAMPTZ '2026-03-02 10:00:00+00',
        TIMESTAMPTZ '2026-03-02 10:02:00+00'
    ),
    (
        '50000000-0000-4000-8000-000000000004',
        '40000000-0000-4000-8000-000000000006',
        '20000000-0000-4000-8000-000000000003',
        'failed',
        TIMESTAMPTZ '2026-03-04 11:00:00+00',
        TIMESTAMPTZ '2026-03-04 11:01:00+00',
        'Timeout',
        TIMESTAMPTZ '2026-03-04 11:00:00+00',
        TIMESTAMPTZ '2026-03-04 11:01:00+00'
    )
ON CONFLICT (id) DO NOTHING;

-- The same GitHub id is stored twice, once for each run.
INSERT INTO raw_records (
    id,
    collection_run_id,
    monitored_source_id,
    team_id,
    provider_record_id,
    payload,
    collected_at
)
VALUES
    (
        '60000000-0000-4000-8000-000000000001',
        '50000000-0000-4000-8000-000000000001',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        '1001',
        '{"id": 1001, "name": "northwind-demo", "stargazers_count": 50}'::jsonb,
        TIMESTAMPTZ '2026-03-01 12:05:00+00'
    ),
    (
        '60000000-0000-4000-8000-000000000002',
        '50000000-0000-4000-8000-000000000002',
        '40000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        '1001',
        '{"id": 1001, "name": "northwind-demo", "stargazers_count": 62}'::jsonb,
        TIMESTAMPTZ '2026-03-08 12:04:00+00'
    ),
    (
        '60000000-0000-4000-8000-000000000003',
        '50000000-0000-4000-8000-000000000003',
        '40000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        'example/northwind-bert',
        '{"id": "example/northwind-bert", "downloads": 5000, "pipeline_tag": "fill-mask"}'::jsonb,
        TIMESTAMPTZ '2026-03-02 10:02:00+00'
    )
ON CONFLICT (collection_run_id, provider_record_id) DO NOTHING;

-- Placeholders only. No transformation has been applied.
INSERT INTO processed_records (
    id,
    raw_record_id,
    collection_run_id,
    team_id,
    status,
    processed_at,
    summary,
    created_at,
    updated_at
)
VALUES
    (
        '70000000-0000-4000-8000-000000000001',
        '60000000-0000-4000-8000-000000000001',
        '50000000-0000-4000-8000-000000000001',
        '20000000-0000-4000-8000-000000000001',
        'pending',
        NULL,
        NULL,
        TIMESTAMPTZ '2026-03-01 12:06:00+00',
        TIMESTAMPTZ '2026-03-01 12:06:00+00'
    ),
    (
        '70000000-0000-4000-8000-000000000002',
        '60000000-0000-4000-8000-000000000002',
        '50000000-0000-4000-8000-000000000002',
        '20000000-0000-4000-8000-000000000001',
        'pending',
        NULL,
        NULL,
        TIMESTAMPTZ '2026-03-08 12:05:00+00',
        TIMESTAMPTZ '2026-03-08 12:05:00+00'
    ),
    (
        '70000000-0000-4000-8000-000000000003',
        '60000000-0000-4000-8000-000000000003',
        '50000000-0000-4000-8000-000000000003',
        '20000000-0000-4000-8000-000000000001',
        'pending',
        NULL,
        NULL,
        TIMESTAMPTZ '2026-03-02 10:03:00+00',
        TIMESTAMPTZ '2026-03-02 10:03:00+00'
    )
ON CONFLICT (raw_record_id) DO NOTHING;

COMMIT;

-- Verification queries (not executed):
--
-- SELECT o.name AS organisation, t.name AS team, count(ms.id) AS sources
-- FROM organisations o
-- JOIN teams t ON t.organisation_id = o.id
-- LEFT JOIN monitored_sources ms ON ms.team_id = t.id
-- GROUP BY o.name, t.name
-- ORDER BY o.name, t.name;
--
-- SELECT u.email, u.is_application_admin, t.name AS team, tm.role
-- FROM users u
-- JOIN team_memberships tm ON tm.user_id = u.id
-- JOIN teams t ON t.id = tm.team_id
-- ORDER BY u.email, t.name;
--
-- SELECT provider_record_id, started_at, payload->>'stargazers_count' AS stars
-- FROM raw_records rr
-- JOIN collection_runs cr ON cr.id = rr.collection_run_id
-- WHERE provider_record_id = '1001'
-- ORDER BY started_at;
--
-- This insert is expected to fail. Jordan is a Knowledge member, and the
-- pytorch GitHub source belongs to Platform.
-- INSERT INTO user_watchlists (user_id, monitored_source_id, team_id)
-- VALUES (
--     '30000000-0000-4000-8000-000000000005',
--     '40000000-0000-4000-8000-000000000001',
--     '20000000-0000-4000-8000-000000000001'
-- );
