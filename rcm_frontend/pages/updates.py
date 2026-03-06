"""Regulatory Updates page — browse and filter updates."""

import streamlit as st

from rcm_frontend import api_client

JURISDICTIONS = ["All", "us_federal", "us_ca", "us_ny", "eu", "uk"]


def render():
    st.title("Regulatory Updates")

    # Filters
    col1, col2, col3 = st.columns(3)
    with col1:
        jurisdiction = st.selectbox("Jurisdiction", JURISDICTIONS)
    with col2:
        search = st.text_input("Search", placeholder="Search titles and summaries...")
    with col3:
        page_size = st.selectbox("Per page", [10, 20, 50], index=1)

    jur_filter = jurisdiction if jurisdiction != "All" else None

    try:
        data = api_client.list_updates(
            page=1,
            page_size=page_size,
            jurisdiction=jur_filter,
            search=search if search else None,
        )
    except Exception as e:
        st.error(f"Failed to load updates: {e}")
        return

    items = data.get("items", [])
    total = data.get("total", 0)
    st.caption(f"Showing {len(items)} of {total} updates")

    if not items:
        st.info("No updates found. Try fetching from sources first.")
        return

    for update in items:
        with st.expander(
            f"{update['title']} — {update['jurisdiction']} "
            f"({update.get('published_at', 'N/A')[:10] if update.get('published_at') else 'N/A'})"
        ):
            if update.get("summary"):
                st.markdown(update["summary"][:500])
            st.markdown(f"**Source ID:** {update['source_id']} | **Type:** {update.get('document_type', 'N/A')}")
            if update.get("topics"):
                st.markdown(f"**Topics:** {', '.join(update['topics'])}")
            if update.get("url"):
                st.markdown(f"[View original]({update['url']})")

            # View full detail
            if st.button("View Full Detail", key=f"detail_{update['id']}"):
                detail = api_client.get_update(update["id"])
                if detail.get("full_text"):
                    st.markdown("**Full text:**")
                    st.text_area("", detail["full_text"][:3000], height=200, key=f"ft_{update['id']}")
