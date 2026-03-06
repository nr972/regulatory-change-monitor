"""Sources page — manage regulatory data sources."""

import streamlit as st

from rcm_frontend import api_client


def render():
    st.title("Regulatory Sources")

    sources = api_client.list_sources()

    if sources:
        for s in sources:
            status = "Enabled" if s["enabled"] else "Disabled"
            last_fetch = s.get("last_fetched_at", "Never")
            if last_fetch and last_fetch != "Never":
                last_fetch = last_fetch[:19]

            with st.expander(f"{s['name']} ({s['jurisdiction']}) — {status}"):
                st.markdown(f"**Type:** {s['source_type']} | **Scraper:** {s['scraper_key']}")
                st.markdown(f"**URL:** {s['url']}")
                st.markdown(f"**Last fetched:** {last_fetch}")
                st.markdown(f"**Fetch interval:** {s['fetch_interval_minutes']} minutes")

                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("Fetch Now", key=f"fetch_{s['id']}"):
                        with st.spinner("Fetching..."):
                            result = api_client.trigger_fetch(source_id=s["id"])
                        st.success(
                            f"Found {result.get('updates_found', 0)} updates, "
                            f"{result.get('updates_new', 0)} new"
                        )
                        st.rerun()
                with col2:
                    new_state = not s["enabled"]
                    label = "Enable" if not s["enabled"] else "Disable"
                    if st.button(label, key=f"toggle_{s['id']}"):
                        api_client.update_source(s["id"], {"enabled": new_state})
                        st.rerun()
                with col3:
                    if st.button("Delete", key=f"del_{s['id']}"):
                        api_client.delete_source(s["id"])
                        st.rerun()
    else:
        st.info("No sources configured.")

    # Fetch all
    st.markdown("---")
    col_fetch_all, _ = st.columns(2)
    with col_fetch_all:
        if st.button("Fetch All Sources"):
            with st.spinner("Fetching from all sources..."):
                result = api_client.trigger_fetch()
            st.success(
                f"Fetch complete: {result.get('updates_found', 0)} found, "
                f"{result.get('updates_new', 0)} new"
            )
            st.rerun()

    # Add new source
    st.markdown("---")
    st.subheader("Add New Source")

    with st.form("add_source"):
        name = st.text_input("Source Name")
        source_type = st.selectbox("Type", ["rss", "api", "web_scrape"])
        url = st.text_input("URL")
        jurisdiction = st.selectbox("Jurisdiction", ["us_federal", "us_ca", "us_ny", "eu", "uk"])
        scraper_key = st.selectbox(
            "Scraper",
            ["rss", "federal_register", "eurlex", "uk_legislation", "state_ca", "state_ny", "web_generic"],
        )

        if st.form_submit_button("Add Source"):
            if not name or not url:
                st.error("Name and URL are required")
            else:
                data = {
                    "name": name,
                    "source_type": source_type,
                    "url": url,
                    "jurisdiction": jurisdiction,
                    "scraper_key": scraper_key,
                }
                try:
                    api_client.create_source(data)
                    st.success(f"Source '{name}' added")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed to add source: {e}")
