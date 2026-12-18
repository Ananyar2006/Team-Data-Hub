import streamlit as st
from sqlalchemy import text
from database.connection import get_engine

def get_registered_user(email):
    with get_engine().connect() as connection:
        result = connection.execute(
            text("""
                SELECT id, email, display_name,
                       is_application_admin
                FROM users
                WHERE LOWER(email) = LOWER(:email)
            """),
            {"email": email}
        ).mappings().one_or_none()

        return dict(result) if result else None


def require_login():
    if not st.user.is_logged_in:
        st.title("Team Data Hub")
        st.write("Sign in to access your team's dashboard.")

        if st.button("Sign in with Google"):
            st.login()

        st.stop()

    email = st.user.get("email")

    if not email or st.user.get("email_verified") is not True:
        st.error("A verified Google email is required.")

        if st.button("Sign out"):
            st.logout()

        st.stop()

    user = get_registered_user(email)

    if user is None:
        st.error("Your account is not registered. Contact the administrator.")

        if st.button("Sign out"):
            st.logout()

        st.stop()

    return user