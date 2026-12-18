import pandas as pd
from sqlalchemy import text

from database.connection import get_engine
from auth.permissions import require_team_access


def read_query(query, params=None):
    with get_engine().connect() as connection:
        return pd.read_sql_query(
            text(query),
            connection,
            params=params or {}
        )


def get_organisations(user_id):
    return read_query("""
        SELECT DISTINCT o.id, o.name
        FROM organisations o
        JOIN users u ON u.id = :user_id
        WHERE u.is_application_admin = true
           OR EXISTS (
                SELECT 1
                FROM teams t
                JOIN team_memberships tm
                    ON tm.team_id = t.id
                WHERE t.organisation_id = o.id
                  AND tm.user_id = u.id
           )
        ORDER BY o.name
    """, {"user_id": user_id})


def get_teams(user_id, organisation_id):
    return read_query("""
        SELECT t.id, t.name
        FROM teams t
        JOIN users u ON u.id = :user_id
        WHERE t.organisation_id = :organisation_id
          AND (
                u.is_application_admin = true
                OR EXISTS (
                    SELECT 1
                    FROM team_memberships tm
                    WHERE tm.team_id = t.id
                      AND tm.user_id = u.id
                )
          )
        ORDER BY t.name
    """, {
        "user_id": user_id,
        "organisation_id": organisation_id
    })


def get_dashboard_records(user_id, team_id):
    require_team_access(user_id, team_id)

    return read_query("""
        SELECT DISTINCT ON (
            rr.monitored_source_id,
            rr.provider_record_id
        )
            ms.provider,
            ms.source_key,
            rr.provider_record_id,
            rr.collected_at,
            pr.summary
        FROM processed_records pr
        JOIN raw_records rr
            ON pr.raw_record_id = rr.id
        JOIN monitored_sources ms
            ON rr.monitored_source_id = ms.id
        WHERE pr.team_id = :team_id
          AND pr.status = 'processed'
          AND ms.enabled = true
        ORDER BY
            rr.monitored_source_id,
            rr.provider_record_id,
            rr.collected_at DESC,
            rr.id DESC
    """, {"team_id": team_id})


def get_source_summary(user_id, team_id):
    require_team_access(user_id, team_id)

    return read_query("""
        SELECT provider, COUNT(*) AS total
        FROM monitored_sources
        WHERE team_id = :team_id
          AND enabled = true
        GROUP BY provider
        ORDER BY provider
    """, {"team_id": team_id})


def get_collection_history(user_id, team_id):
    require_team_access(user_id, team_id)

    return read_query("""
        SELECT
            ms.provider,
            ms.source_key,
            cr.status,
            cr.started_at,
            cr.finished_at,
            cr.error_type
        FROM collection_runs cr
        JOIN monitored_sources ms
            ON cr.monitored_source_id = ms.id
        WHERE cr.team_id = :team_id
        ORDER BY cr.started_at DESC
        LIMIT 50
    """, {"team_id": team_id})