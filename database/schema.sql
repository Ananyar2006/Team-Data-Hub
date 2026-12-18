-- Team Data Hub relational schema.
-- Apply with psql. The script is safe to run more than once.
-- It creates missing tables, constraints and indexes.
-- It does not delete existing tables or replace a constraint that is
-- already present. Changing a constraint later needs a separate migration.
--
-- Provider names match ingestion/pipeline.py:
--   github, huggingface, stackexchange.
-- Team roles are manager and member.
-- Application-wide Admin is users.is_application_admin, not a team role.
--
-- updated_at is not maintained by a trigger. Application code sets it
-- when it changes a row. Raw records are snapshots and have collected_at
-- instead of updated_at.
--
-- Access rules this schema does not enforce
-- -----------------------------------------
-- Database login roles are not Admin, Manager or Member.
-- Row Level Security is intentionally not used. Every application query
-- must apply these rules itself:
--
-- 1. Team scope. A user who is not an application admin may read teams,
--    sources, runs, raw records and processed records only for teams
--    listed in that user's team_memberships rows. team_id is stored on
--    the child tables so queries can filter without trusting a join the
--    caller assembled by hand.
-- 2. Organisation scope. A non-admin user may see an organisation only
--    when they belong to one of its teams.
-- 3. Application admin. is_application_admin may read and administer
--    every organisation. It does not create a team role, and a team role
--    does not grant application admin. An admin still needs a membership
--    row to keep a personal watchlist.
-- 4. Team manager. role = 'manager' may manage memberships and monitored
--    sources for that team only. A manager of one team is not a manager
--    of another team, even if they are a member there.
-- 5. Team member. role = 'member' may read that team's collected data
--    and manage only their own user_watchlists rows. Members do not
--    create sources, change memberships or read another person's
--    watchlist.
-- 6. Watchlists. Composite foreign keys reject a source on a team the
--    user does not belong to. Application code must set team_id from the
--    source row and ignore a team id supplied by the client.
-- 7. Provider record identity is chosen by application code:
--    GitHub uses the record id, Hugging Face uses the model id, and
--    Stack Exchange uses question_id. Store it as text. The same value
--    may appear again in a later collection run, but not twice in one run.
-- 8. Store email addresses and Stack Exchange tags in lower case.
--    GitHub account names and Hugging Face search text are stored after
--    trimming, without a case change. Checks reject other forms; they
--    do not rewrite them.
-- 9. Collection jobs must skip sources with enabled = false. History for
--    a disabled source stays in the database.
-- 10. Provider credentials stay in the environment. These tables do not
--     store login secrets or API credentials. Do not log DATABASE_URL.

\set ON_ERROR_STOP on

BEGIN;

SET LOCAL search_path TO public;

CREATE TABLE IF NOT EXISTS organisations (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    name text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS teams (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    organisation_id uuid NOT NULL,
    name text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS users (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    email text NOT NULL,
    display_name text NOT NULL,
    is_application_admin boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS team_memberships (
    user_id uuid NOT NULL,
    team_id uuid NOT NULL,
    role text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS monitored_sources (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    team_id uuid NOT NULL,
    provider text NOT NULL,
    source_key text NOT NULL,
    enabled boolean NOT NULL DEFAULT true,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS collection_runs (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    monitored_source_id uuid NOT NULL,
    team_id uuid NOT NULL,
    status text NOT NULL,
    started_at timestamptz NOT NULL DEFAULT now(),
    finished_at timestamptz,
    error_type text,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS raw_records (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    collection_run_id uuid NOT NULL,
    monitored_source_id uuid NOT NULL,
    team_id uuid NOT NULL,
    provider_record_id text NOT NULL,
    payload jsonb NOT NULL,
    collected_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS processed_records (
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    raw_record_id uuid NOT NULL,
    collection_run_id uuid NOT NULL,
    team_id uuid NOT NULL,
    status text NOT NULL DEFAULT 'pending',
    processed_at timestamptz,
    summary jsonb,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS user_watchlists (
    user_id uuid NOT NULL,
    monitored_source_id uuid NOT NULL,
    team_id uuid NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

-- Session-local helper. It is not a permanent application object.
-- A second run skips any constraint name that already exists.
CREATE OR REPLACE FUNCTION pg_temp.add_constraint(
    target_table text,
    constraint_name text,
    constraint_definition text
) RETURNS void
LANGUAGE plpgsql
AS $function$
BEGIN
    PERFORM 1
    FROM pg_constraint
    WHERE conname = constraint_name
      AND conrelid = format('%I.%I', 'public', target_table)::regclass;

    IF NOT FOUND THEN
        EXECUTE format(
            'ALTER TABLE %I.%I ADD CONSTRAINT %I ',
            'public',
            target_table,
            constraint_name
        ) || constraint_definition;
    END IF;
END;
$function$;

DO $apply$
BEGIN
    PERFORM pg_temp.add_constraint(
        'organisations',
        'organisations_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'organisations',
        'organisations_name_unique',
        $sql$UNIQUE (name)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'organisations',
        'organisations_name_check',
        $sql$CHECK (char_length(name) BETWEEN 1 AND 100 AND name = btrim(name))$sql$
    );

    PERFORM pg_temp.add_constraint(
        'teams',
        'teams_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'teams',
        'teams_organisation_name_unique',
        $sql$UNIQUE (organisation_id, name)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'teams',
        'teams_name_check',
        $sql$CHECK (char_length(name) BETWEEN 1 AND 100 AND name = btrim(name))$sql$
    );
    PERFORM pg_temp.add_constraint(
        'teams',
        'teams_organisation_fk',
        $sql$FOREIGN KEY (organisation_id) REFERENCES organisations (id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'users',
        'users_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'users',
        'users_email_unique',
        $sql$UNIQUE (email)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'users',
        'users_email_check',
        $sql$CHECK (email = lower(email) AND char_length(email) <= 254 AND email ~ '^[a-z0-9._+-]+@[a-z0-9.-]+\.[a-z]{2,}$')$sql$
    );
    PERFORM pg_temp.add_constraint(
        'users',
        'users_display_name_check',
        $sql$CHECK (char_length(display_name) BETWEEN 1 AND 100 AND display_name = btrim(display_name))$sql$
    );

    PERFORM pg_temp.add_constraint(
        'team_memberships',
        'team_memberships_pkey',
        $sql$PRIMARY KEY (user_id, team_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'team_memberships',
        'team_memberships_role_check',
        $sql$CHECK (role IN ('manager', 'member'))$sql$
    );
    PERFORM pg_temp.add_constraint(
        'team_memberships',
        'team_memberships_user_fk',
        $sql$FOREIGN KEY (user_id) REFERENCES users (id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );
    PERFORM pg_temp.add_constraint(
        'team_memberships',
        'team_memberships_team_fk',
        $sql$FOREIGN KEY (team_id) REFERENCES teams (id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_team_provider_key_unique',
        $sql$UNIQUE (team_id, provider, source_key)$sql$
    );
    -- Lets child rows reference the source and its team together.
    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_id_team_unique',
        $sql$UNIQUE (id, team_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_provider_check',
        $sql$CHECK (provider IN ('github', 'huggingface', 'stackexchange'))$sql$
    );
    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_source_key_check',
        $sql$CHECK (
            char_length(source_key) BETWEEN 1 AND 100
            AND source_key = btrim(source_key)
            AND (
                (
                    provider = 'github'
                    AND char_length(source_key) <= 39
                    AND source_key ~ '^[A-Za-z0-9]+(-[A-Za-z0-9]+)*$'
                )
                OR provider = 'huggingface'
                OR (
                    provider = 'stackexchange'
                    AND source_key ~ '^[a-z0-9.+#-]{1,35}$'
                )
            )
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'monitored_sources',
        'monitored_sources_team_fk',
        $sql$FOREIGN KEY (team_id) REFERENCES teams (id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    -- Lets a raw record prove it belongs to this run, source and team.
    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_id_source_team_unique',
        $sql$UNIQUE (id, monitored_source_id, team_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_status_check',
        $sql$CHECK (status IN ('running', 'success', 'failed'))$sql$
    );
    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_timing_check',
        $sql$CHECK (
            (status = 'running' AND finished_at IS NULL)
            OR (
                status IN ('success', 'failed')
                AND finished_at IS NOT NULL
                AND finished_at >= started_at
            )
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_error_type_check',
        $sql$CHECK (
            (
                status = 'failed'
                AND error_type IS NOT NULL
                AND error_type ~ '^[A-Za-z_][A-Za-z0-9_]{0,99}$'
            )
            OR (status <> 'failed' AND error_type IS NULL)
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'collection_runs',
        'collection_runs_source_team_fk',
        $sql$FOREIGN KEY (monitored_source_id, team_id) REFERENCES monitored_sources (id, team_id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_run_record_unique',
        $sql$UNIQUE (collection_run_id, provider_record_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_id_run_team_unique',
        $sql$UNIQUE (id, collection_run_id, team_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_provider_record_id_check',
        $sql$CHECK (
            char_length(provider_record_id) BETWEEN 1 AND 200
            AND provider_record_id = btrim(provider_record_id)
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_payload_check',
        $sql$CHECK (jsonb_typeof(payload) = 'object')$sql$
    );
    PERFORM pg_temp.add_constraint(
        'raw_records',
        'raw_records_run_source_team_fk',
        $sql$FOREIGN KEY (collection_run_id, monitored_source_id, team_id) REFERENCES collection_runs (id, monitored_source_id, team_id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_pkey',
        $sql$PRIMARY KEY (id)$sql$
    );
    -- One placeholder per raw snapshot. Later processing updates this row.
    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_raw_unique',
        $sql$UNIQUE (raw_record_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_status_check',
        $sql$CHECK (status IN ('pending', 'processed', 'failed'))$sql$
    );
    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_timing_check',
        $sql$CHECK (
            (status = 'pending' AND processed_at IS NULL)
            OR (
                status IN ('processed', 'failed')
                AND processed_at IS NOT NULL
            )
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_summary_check',
        $sql$CHECK (
            (summary IS NULL OR jsonb_typeof(summary) = 'object')
            AND
            (status <> 'processed' OR summary IS NOT NULL)
        )$sql$
    );
    PERFORM pg_temp.add_constraint(
        'processed_records',
        'processed_records_raw_run_team_fk',
        $sql$FOREIGN KEY (raw_record_id, collection_run_id, team_id) REFERENCES raw_records (id, collection_run_id, team_id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );

    PERFORM pg_temp.add_constraint(
        'user_watchlists',
        'user_watchlists_pkey',
        $sql$PRIMARY KEY (user_id, monitored_source_id)$sql$
    );
    PERFORM pg_temp.add_constraint(
        'user_watchlists',
        'user_watchlists_source_team_fk',
        $sql$FOREIGN KEY (monitored_source_id, team_id) REFERENCES monitored_sources (id, team_id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );
    -- Same team_id must also be a team the user belongs to.
    PERFORM pg_temp.add_constraint(
        'user_watchlists',
        'user_watchlists_membership_fk',
        $sql$FOREIGN KEY (user_id, team_id) REFERENCES team_memberships (user_id, team_id) ON UPDATE RESTRICT ON DELETE RESTRICT$sql$
    );
END;
$apply$;

-- Membership lists are read by team. The primary key leads with user_id.
CREATE INDEX IF NOT EXISTS idx_team_memberships_team_id
    ON team_memberships (team_id, role);

-- Latest run for one monitored source.
CREATE INDEX IF NOT EXISTS idx_collection_runs_source_started
    ON collection_runs (monitored_source_id, started_at DESC);

-- Team activity feed. team_id is not the leading key of the unique tuple.
CREATE INDEX IF NOT EXISTS idx_collection_runs_team_id
    ON collection_runs (team_id, started_at DESC);

-- Raw snapshots for one team, newest first.
CREATE INDEX IF NOT EXISTS idx_raw_records_team_id
    ON raw_records (team_id, collected_at DESC);

-- History of one source across collection runs.
CREATE INDEX IF NOT EXISTS idx_raw_records_monitored_source_id
    ON raw_records (monitored_source_id, collected_at DESC);

-- Processed placeholders are queried by team and by run.
CREATE INDEX IF NOT EXISTS idx_processed_records_team_id
    ON processed_records (team_id);

CREATE INDEX IF NOT EXISTS idx_processed_records_collection_run_id
    ON processed_records (collection_run_id);

-- Who watches a source. The primary key leads with user_id.
CREATE INDEX IF NOT EXISTS idx_user_watchlists_monitored_source_id
    ON user_watchlists (monitored_source_id);

-- Watchlists inside one team.
CREATE INDEX IF NOT EXISTS idx_user_watchlists_team_id
    ON user_watchlists (team_id);

COMMENT ON TABLE organisations IS
    'Customer organisations. Users reach an organisation through team membership.';
COMMENT ON TABLE teams IS
    'A team belongs to one organisation. Source configuration is owned by a team.';
COMMENT ON TABLE users IS
    'Application users identified by email. Credential storage is outside this schema.';
COMMENT ON TABLE team_memberships IS
    'One row per user and team. Role is manager or member for that team only.';
COMMENT ON TABLE monitored_sources IS
    'A team watches one GitHub account, Hugging Face search or Stack Exchange tag.';
COMMENT ON TABLE collection_runs IS
    'One attempt to collect a single monitored source.';
COMMENT ON TABLE raw_records IS
    'Original provider payloads. One row is one snapshot inside a collection run.';
COMMENT ON TABLE processed_records IS
    'Placeholder beside a raw snapshot. Transformation is applied by later application code.';
COMMENT ON TABLE user_watchlists IS
    'Sources a user watches. The source team must be a team that user belongs to.';

COMMENT ON COLUMN monitored_sources.source_key IS
    'GitHub account, Hugging Face search text, or lower-case Stack Exchange tag.';
COMMENT ON COLUMN monitored_sources.provider IS
    'github, huggingface or stackexchange, matching the ingestion package.';
COMMENT ON COLUMN users.is_application_admin IS
    'Application-wide Admin. Independent of team manager and member roles.';
COMMENT ON COLUMN collection_runs.team_id IS
    'Must match the monitored source team. Enforced by a composite foreign key.';
COMMENT ON COLUMN collection_runs.error_type IS
    'Python exception class name when status is failed. Not an error message or URL.';
COMMENT ON COLUMN raw_records.provider_record_id IS
    'GitHub id, Hugging Face model id, or Stack Exchange question_id, stored as text.';
COMMENT ON COLUMN raw_records.payload IS
    'Original provider object, kept so it can be processed again later.';
COMMENT ON COLUMN processed_records.status IS
    'pending, processed or failed. New rows stay pending until a later processing step.';
COMMENT ON COLUMN processed_records.summary IS
    'Optional processed summary object. Empty until transformation is implemented.';

COMMIT;
