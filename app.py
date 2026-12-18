import pandas as pd
import plotly.express as px
import streamlit as st
from sqlalchemy.exc import SQLAlchemyError
from auth.authentication import require_login

from database.queries import (
    get_organisations,
    get_teams,
    get_dashboard_records,
    get_source_summary,
    get_collection_history
)

st.set_page_config(
    page_title="Team Data Hub",
    page_icon="📊",
    layout="wide"
)

current_user = require_login()

st.sidebar.write(
    f"Signed in as: {current_user['display_name']}"
)

if st.sidebar.button("Sign out"):
    st.logout()
    
st.title("Team Data Hub")
st.caption("Engineering and AI Technology Intelligence")

st.warning(
    "Local development preview. "
    "Authentication and role-based access are not enabled yet."
)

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
    organisations = get_organisations()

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

    teams = get_teams(organisation_id)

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

    if st.sidebar.button("Refresh dashboard"):
        st.rerun()

    records = get_dashboard_records(team_id)
    sources = get_source_summary(team_id)
    history = get_collection_history(team_id)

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