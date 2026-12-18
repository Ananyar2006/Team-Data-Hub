import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from auth.authentication import require_login
from auth.permissions import get_team_role

from database.queries import (
    get_organisations,
    get_teams,
    get_dashboard_records,
    get_source_summary,
    get_collection_history,
    get_monitored_sources,
    set_source_enabled,
    get_team_members,
    get_watchlist,
    add_to_watchlist,
    remove_from_watchlist
)

st.set_page_config(
    page_title="Team Data Hub",
    page_icon="📊",
    layout="wide"
)

current_user = require_login()
user_id = current_user["id"]

st.sidebar.write(
    f"Signed in as: {current_user['display_name']}"
)

if st.sidebar.button("Sign out"):
    st.logout()

st.title("Team Data Hub")
st.caption("Engineering and AI Technology Intelligence")

PROVIDER_NAMES = {
    "github": "GitHub",
    "huggingface": "Hugging Face",
    "stackexchange": "Stack Overflow"
}


def prepare_records(records):
    rows = []

    for record in records.to_dict("records"):
        summary = record["summary"]

        rows.append({
            "provider": record["provider"],
            "source": record["source_key"],
            "title": summary.get("title", ""),
            "category": summary.get("category", ""),
            "url": summary.get("url", ""),
            "activity_at": summary.get("activity_at"),
            **summary.get("metrics", {})
        })

    return pd.DataFrame(rows)


def show_provider(data, provider, metrics, ranking_metric):
    if data.empty:
        st.info("No processed records available.")
        return

    subset = data[data["provider"] == provider].copy()

    if subset.empty:
        st.info("No records available for this provider.")
        return

    columns = [
        "title",
        "source",
        "category",
        *metrics,
        "url"
    ]

    available_columns = [
        column for column in columns
        if column in subset.columns
    ]

    st.dataframe(
        subset[available_columns],
        hide_index=True,
        width="stretch"
    )

    if ranking_metric in subset.columns:
        top_records = subset.nlargest(
            10, ranking_metric
        )

        figure = px.bar(
            top_records,
            x=ranking_metric,
            y="title",
            orientation="h",
            title=f"Top records by {ranking_metric}",
            labels={"title": "Resource"}
        )

        figure.update_layout(
            yaxis={"categoryorder": "total ascending"}
        )

        st.plotly_chart(
            figure,
            width="stretch"
        )


try:
    organisations = get_organisations(user_id)

    if organisations.empty:
        st.info("No organisations configured.")
        st.stop()

    st.sidebar.header("Dashboard filters")

    organisation_id = st.sidebar.selectbox(
        "Organisation",
        organisations["id"].tolist(),
        format_func=lambda value: organisations.loc[
            organisations["id"] == value, "name"
        ].iloc[0]
    )

    teams = get_teams(user_id, organisation_id)

    if teams.empty:
        st.info("No teams available.")
        st.stop()

    team_id = st.sidebar.selectbox(
        "Team",
        teams["id"].tolist(),
        format_func=lambda value: teams.loc[
            teams["id"] == value, "name"
        ].iloc[0]
    )

    role = get_team_role(user_id, team_id)

    if role is None:
        st.error("You do not have access to this team.")
        st.stop()

    st.sidebar.write(f"Role: {role.title()}")

    if st.sidebar.button("Refresh dashboard"):
        st.rerun()

    records = get_dashboard_records(user_id, team_id)
    sources = get_source_summary(user_id, team_id)
    history = get_collection_history(user_id, team_id)

except PermissionError:
    st.error("You do not have permission to access this data.")
    st.stop()

except SQLAlchemyError:
    st.error(
        "Unable to retrieve database information. "
        "Please check the database connection."
    )
    st.stop()


data = prepare_records(records)

source_count = (
    int(sources["total"].sum())
    if not sources.empty else 0
)

failed_runs = (
    int((history["status"] == "failed").sum())
    if not history.empty else 0
)

col1, col2, col3 = st.columns(3)

col1.metric("Monitored sources", source_count)
col2.metric("Latest records", len(records))
col3.metric("Failures in recent runs", failed_runs)

st.subheader("Records by provider")

if not data.empty:
    counts = data["provider"].value_counts()

    counts = counts.reindex(
        list(PROVIDER_NAMES),
        fill_value=0
    )

    counts.index = counts.index.map(PROVIDER_NAMES)

    chart_data = counts.rename("Records").reset_index()
    chart_data.columns = ["Provider", "Records"]

    st.bar_chart(
        chart_data,
        x="Provider",
        y="Records",
        horizontal=True,
        height=220
    )

else:
    st.info("No data available for this team.")
github_tab, hf_tab, stack_tab = st.tabs([
    "GitHub",
    "Hugging Face",
    "Stack Overflow"
])

with github_tab:
    show_provider(
        data,
        "github",
        ["stars", "forks", "open_issues"],
        "stars"
    )

with hf_tab:
    show_provider(
        data,
        "huggingface",
        ["downloads", "likes"],
        "downloads"
    )

with stack_tab:
    show_provider(
        data,
        "stackexchange",
        ["views", "score", "answers"],
        "views"
    )

st.subheader("Recent collection history")

history_display = history.copy()

history_display["provider"] = (
    history_display["provider"].map(PROVIDER_NAMES)
)

history_display = history_display.rename(columns={
    "provider": "Provider",
    "source_key": "Source",
    "status": "Status",
    "started_at": "Started at (UTC)",
    "finished_at": "Finished at (UTC)",
    "error_type": "Error"
})

st.dataframe(
    history_display,
    hide_index=True,
    width="stretch"
)

st.divider()

try:
    monitored = get_monitored_sources(user_id, team_id)

    if role in ("admin", "manager"):
        st.subheader("Team management")

        with st.expander("Manage monitored sources"):
            if monitored.empty:
                st.info("No monitored sources configured.")
            else:
                for source in monitored.to_dict("records"):
                    col_a, col_b = st.columns([3, 1])

                    with col_a:
                        provider = PROVIDER_NAMES.get(
                            source["provider"],
                            source["provider"]
                        )

                        status = (
                            "Enabled" if source["enabled"]
                            else "Disabled"
                        )

                        st.write(
                            f"{provider} - {source['source_key']} "
                            f"({status})"
                        )

                    with col_b:
                        action = (
                            "Disable" if source["enabled"]
                            else "Enable"
                        )

                        if st.button(
                            action,
                            key=f"source_{source['id']}"
                        ):
                            set_source_enabled(
                                user_id,
                                team_id,
                                source["id"],
                                not source["enabled"]
                            )

                            st.rerun()

        with st.expander("Team members"):
            members = get_team_members(user_id, team_id)

            st.dataframe(
                members.rename(columns={
                    "display_name": "Name",
                    "role": "Team Role"
                }),
                hide_index=True,
                width="stretch"
            )

    st.subheader("My watchlist")

    watchlist = get_watchlist(user_id, team_id)

    if watchlist.empty:
        st.info("Your watchlist is empty.")
    else:
        st.dataframe(
            watchlist[["provider", "source_key", "enabled"]],
            hide_index=True,
            width="stretch"
        )

    saved_ids = set(watchlist["id"])

    available = monitored[
        monitored["enabled"]
        & ~monitored["id"].isin(saved_ids)
    ]

    if not available.empty:
        labels = {
            row["id"]: (
                f"{PROVIDER_NAMES.get(row['provider'], row['provider'])}"
                f" - {row['source_key']}"
            )
            for row in available.to_dict("records")
        }

        selected_source = st.selectbox(
            "Add a source to your watchlist",
            list(labels),
            format_func=lambda value: labels[value]
        )

        if st.button("Add to watchlist"):
            added = add_to_watchlist(
                user_id, team_id, selected_source
            )

            if added:
                st.rerun()
            else:
                st.warning(
                    "An active team membership is required "
                    "to save this source."
                )

    if not watchlist.empty:
        saved_labels = {
            row["id"]: (
                f"{row['provider']} - {row['source_key']}"
            )
            for row in watchlist.to_dict("records")
        }

        selected_saved = st.selectbox(
            "Remove a saved source",
            list(saved_labels),
            format_func=lambda value: saved_labels[value]
        )

        if st.button("Remove from watchlist"):
            remove_from_watchlist(
                user_id, team_id, selected_saved
            )

            st.rerun()

except PermissionError:
    st.error("You do not have permission for this operation.")

except SQLAlchemyError:
    st.error("Unable to complete the database operation.")

st.caption(
    "External technology activity from public APIs. "
    "This dashboard does not measure internal employee performance."
)