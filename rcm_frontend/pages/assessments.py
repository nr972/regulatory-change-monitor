"""Impact Assessments page — view and manage assessments."""

import streamlit as st

from rcm_frontend import api_client


def render():
    st.title("Impact Assessments")

    display_mode = st.session_state.get("display_mode", "multi_dimensional")

    # Filters
    col1, col2 = st.columns(2)
    with col1:
        traffic_filter = st.selectbox("Impact Level", ["All", "high", "medium", "low"])
    with col2:
        profiles = api_client.list_profiles()
        profile_options = {p["name"]: p["id"] for p in profiles}
        profile_names = ["All"] + list(profile_options.keys())
        selected_profile = st.selectbox("Profile", profile_names)

    profile_id = profile_options.get(selected_profile) if selected_profile != "All" else None
    tl_filter = traffic_filter if traffic_filter != "All" else None

    # Batch assess button
    if profiles:
        col_batch, col_refresh = st.columns(2)
        with col_batch:
            if st.button("Assess All Unassessed Updates"):
                target_profile = profile_id or (profiles[0]["id"] if profiles else None)
                if target_profile:
                    with st.spinner("Running batch assessment..."):
                        results = api_client.batch_assess(target_profile)
                    st.success(f"Assessed {len(results)} updates")
                    st.rerun()

    try:
        assessments = api_client.list_assessments(
            profile_id=profile_id,
            traffic_light=tl_filter,
        )
    except Exception as e:
        st.error(f"Failed to load assessments: {e}")
        return

    if not assessments:
        st.info("No assessments found. Fetch updates and run batch assessment.")
        return

    for a in assessments:
        try:
            update = api_client.get_update(a["update_id"])
            title = update.get("title", "Unknown")
        except Exception:
            title = f"Update #{a['update_id']}"

        color_map = {"high": "red", "medium": "orange", "low": "green"}
        color = color_map.get(a["traffic_light"], "gray")

        with st.expander(f":{color}_circle: {title}"):
            if display_mode == "multi_dimensional":
                cols = st.columns(4)
                cols[0].metric("Relevance", f"{a['relevance_score']}/5")
                cols[1].metric("Urgency", f"{a['urgency_score']}/5")
                cols[2].metric("Compliance Effort", f"{a['compliance_effort_score']}/5")
                cols[3].metric("Business Impact", f"{a['business_impact_score']}/5")
            elif display_mode == "simple":
                cols = st.columns(2)
                cols[0].metric("Relevance", f"{round(a['aggregate_relevance'])}/5")
                cols[1].metric("Impact", f"{round(a['aggregate_impact'])}/5")
            else:
                labels = {
                    "high": "HIGH IMPACT - Immediate attention required",
                    "medium": "MEDIUM IMPACT - Review recommended",
                    "low": "LOW IMPACT - Monitor only",
                }
                st.markdown(f"**{labels.get(a['traffic_light'], a['traffic_light'])}**")

            st.markdown(f"**Method:** {a['classification_method']}")
            st.markdown(a.get("explanation", ""))

            if a.get("recommended_actions"):
                st.markdown("**Recommended Actions:**")
                for action in a["recommended_actions"]:
                    st.markdown(f"- {action}")

            if a.get("affected_departments"):
                st.markdown(f"**Affected Departments:** {', '.join(a['affected_departments'])}")
