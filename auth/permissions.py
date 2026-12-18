from sqlalchemy import text
from database.connection import get_engine

def get_team_role(user_id, team_id):
    with get_engine().connect() as connection:
        return connection.execute(
            text("""
                SELECT CASE
                    WHEN u.is_application_admin THEN 'admin'
                    ELSE tm.role
                END
                FROM users u
                CROSS JOIN teams t
                LEFT JOIN team_memberships tm
                    ON tm.user_id = u.id
                    AND tm.team_id = t.id
                WHERE u.id = :user_id
                  AND t.id = :team_id
            """),
            {
                "user_id": user_id,
                "team_id": team_id
            }
        ).scalar_one_or_none()


def require_team_access(user_id, team_id):
    role = get_team_role(user_id, team_id)

    if role not in ("admin", "manager", "member"):
        raise PermissionError("Access to this team is denied.")

    return role


def require_manager_access(user_id, team_id):
    role = require_team_access(user_id, team_id)

    if role not in ("admin", "manager"):
        raise PermissionError("Manager access is required.")

    return role