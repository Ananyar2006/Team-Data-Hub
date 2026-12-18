BEGIN;

ALTER TABLE collection_runs
DROP CONSTRAINT IF EXISTS collection_runs_error_type_check;

ALTER TABLE collection_runs
ADD CONSTRAINT collection_runs_error_type_check
CHECK (
    (
        status = 'failed'
        AND error_type IS NOT NULL
        AND error_type ~ '^[A-Za-z_][A-Za-z0-9_]{0,99}$'
    )
    OR
    (
        status <> 'failed'
        AND error_type IS NULL
    )
);

ALTER TABLE processed_records
DROP CONSTRAINT IF EXISTS processed_records_summary_check;

ALTER TABLE processed_records
ADD CONSTRAINT processed_records_summary_check
CHECK (
    (summary IS NULL OR jsonb_typeof(summary) = 'object')
    AND
    (status <> 'processed' OR summary IS NOT NULL)
);

COMMIT;