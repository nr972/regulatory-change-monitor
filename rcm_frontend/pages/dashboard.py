"""Dashboard page — overview stats and recent high-impact updates."""

import streamlit as st

from rcm_frontend import api_client


def render():
    st.title("Dashboard")

    try:
        api_client.health_check()
    except Exception:
        st.error(
            "Cannot connect to the API server. "
            "Make sure the backend is running (uvicorn rcm_app.main:app)."
        )
        return

    # Summary cards
    try:
        summary = api_client.get_assessment_summary()
    except Exception:
        summary = {"total": 0, "high": 0, "medium": 0, "low": 0, "by_jurisdiction": {}}

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Assessments", summary["total"])
    col2.metric("High Impact", summary["high"])
    col3.metric("Medium Impact", summary["medium"])
    col4.metric("Low Impact", summary["low"])

    st.markdown("---")

    # Traffic light distribution
    col_chart, col_jurisdictions = st.columns(2)

    with col_chart:
        st.subheader("Impact Distribution")
        if summary["total"] > 0:
            import pandas as pd

            chart_data = pd.DataFrame({
                "Level": ["High", "Medium", "Low"],
                "Count": [summary["high"], summary["medium"], summary["low"]],
            })
            st.bar_chart(chart_data.set_index("Level"))
        else:
            st.info("No assessments yet. Fetch some regulatory updates and run assessments.")

    with col_jurisdictions:
        st.subheader("By Jurisdiction")
        if summary.get("by_jurisdiction"):
            import pandas as pd

            jur_data = pd.DataFrame(
                list(summary["by_jurisdiction"].items()),
                columns=["Jurisdiction", "Count"],
            )
            st.bar_chart(jur_data.set_index("Jurisdiction"))
        else:
            st.info("No jurisdiction data available.")

    st.markdown("---")

    # Recent high-impact updates
    st.subheader("Recent High-Impact Assessments")
    try:
        high_assessments = api_client.list_assessments(traffic_light="high", page_size=5)
        if high_assessments:
            for a in high_assessments:
                try:
                    update = api_client.get_update(a["update_id"])
                    st.markdown(
                        f"**{update['title']}** "
                        f"| Relevance: {a['relevance_score']}/5 "
                        f"| Impact: {a['traffic_light'].upper()} "
                        f"| [{update['jurisdiction']}]"
                    )
                    st.caption(a.get("explanation", "")[:200])
                except Exception:
                    pass
        else:
            st.info("No high-impact assessments found.")
    except Exception:
        st.info("No assessments available yet.")

    # Recent updates
    st.subheader("Latest Regulatory Updates")
    try:
        updates_data = api_client.list_updates(page_size=10)
        items = updates_data.get("items", [])
        if items:
            for u in items:
                st.markdown(
                    f"- **{u['title']}** ({u['jurisdiction']}) "
                    f"— {u.get('published_at', 'N/A')[:10] if u.get('published_at') else 'N/A'}"
                )
        else:
            st.info("No regulatory updates yet. Go to Sources to add feeds, then fetch.")
    except Exception:
        st.info("No updates available yet.")
