import pandas as pd
from sqlalchemy import text

from database.connection import get_engine
from auth.permissions import (
    require_team_access,
    require_manager_access
)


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

def get_monitored_sources(user_id, team_id):
    require_team_access(user_id, team_id)

    return read_query("""
        SELECT id, provider, source_key, enabled
        FROM monitored_sources
        WHERE team_id = :team_id
        ORDER BY provider, source_key
    """, {"team_id": team_id})


def set_source_enabled(user_id, team_id, source_id, enabled):
    with get_engine().begin() as connection:
        result = connection.execute(
            text("""
                UPDATE monitored_sources ms
                SET enabled = :enabled,
                    updated_at = now()
                WHERE ms.id = :source_id
                  AND ms.team_id = :team_id
                  AND EXISTS (
                      SELECT 1
                      FROM users u
                      WHERE u.id = :user_id
                        AND (
                            u.is_application_admin
                            OR EXISTS (
                                SELECT 1
                                FROM team_memberships tm
                                WHERE tm.user_id = u.id
                                  AND tm.team_id = ms.team_id
                                  AND tm.role = 'manager'
                            )
                        )
                  )
            """),
            {
                "user_id": user_id,
                "team_id": team_id,
                "source_id": source_id,
                "enabled": enabled
            }
        )

        if result.rowcount != 1:
            raise PermissionError("Source update denied.")


def get_team_members(user_id, team_id):
    require_manager_access(user_id, team_id)

    return read_query("""
        SELECT u.display_name, tm.role
        FROM team_memberships tm
        JOIN users u ON u.id = tm.user_id
        WHERE tm.team_id = :team_id
        ORDER BY u.display_name
    """, {"team_id": team_id})


def get_watchlist(user_id, team_id):
    require_team_access(user_id, team_id)

    return read_query("""
        SELECT ms.id, ms.provider, ms.source_key, ms.enabled
        FROM user_watchlists uw
        JOIN monitored_sources ms
            ON ms.id = uw.monitored_source_id
        WHERE uw.user_id = :user_id
          AND uw.team_id = :team_id
        ORDER BY ms.provider, ms.source_key
    """, {
        "user_id": user_id,
        "team_id": team_id
    })


def add_to_watchlist(user_id, team_id, source_id):
    with get_engine().begin() as connection:
        result = connection.execute(
            text("""
                INSERT INTO user_watchlists (
                    user_id, monitored_source_id, team_id
                )
                SELECT :user_id, ms.id, ms.team_id
                FROM monitored_sources ms
                JOIN team_memberships tm
                    ON tm.team_id = ms.team_id
                WHERE ms.id = :source_id
                  AND ms.team_id = :team_id
                  AND tm.user_id = :user_id
                  AND ms.enabled = true
                ON CONFLICT DO NOTHING
            """),
            {
                "user_id": user_id,
                "team_id": team_id,
                "source_id": source_id
            }
        )

        return result.rowcount == 1


def remove_from_watchlist(user_id, team_id, source_id):
    with get_engine().begin() as connection:
        result = connection.execute(
            text("""
                DELETE FROM user_watchlists
                WHERE user_id = :user_id
                  AND team_id = :team_id
                  AND monitored_source_id = :source_id
            """),
            {
                "user_id": user_id,
                "team_id": team_id,
                "source_id": source_id
            }
        )

        return result.rowcount == 1