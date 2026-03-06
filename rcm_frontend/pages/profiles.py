"""Company Profiles page — manage company profiles."""

import streamlit as st

from rcm_frontend import api_client


def render():
    st.title("Company Profiles")

    profiles = api_client.list_profiles()

    if profiles:
        for p in profiles:
            default_badge = " (Default)" if p.get("is_default") else ""
            with st.expander(f"{p['name']}{default_badge}"):
                st.markdown(f"**Description:** {p.get('description', 'N/A')}")
                st.markdown(f"**Industries:** {', '.join(p.get('industries', []))}")
                st.markdown(f"**Jurisdictions:** {', '.join(p.get('jurisdictions', []))}")
                st.markdown(f"**Data Types:** {', '.join(p.get('data_types_processed', []))}")
                st.markdown(f"**AI Systems:** {', '.join(p.get('ai_systems', []))}")
                st.markdown(f"**Compliance Frameworks:** {', '.join(p.get('compliance_frameworks', []))}")
                st.markdown(f"**Keywords:** {', '.join(p.get('keywords', []))}")

                col1, col2 = st.columns(2)
                with col1:
                    if not p.get("is_default"):
                        if st.button("Set as Default", key=f"default_{p['id']}"):
                            api_client.set_default_profile(p["id"])
                            st.rerun()
                with col2:
                    if not p.get("is_default"):
                        if st.button("Delete", key=f"delete_{p['id']}"):
                            api_client.delete_profile(p["id"])
                            st.rerun()
    else:
        st.info("No profiles configured. Create one below.")

    # Create new profile
    st.markdown("---")
    st.subheader("Create New Profile")

    with st.form("create_profile"):
        name = st.text_input("Profile Name")
        description = st.text_area("Description")
        industries = st.text_input("Industries (comma-separated)")
        jurisdictions = st.multiselect(
            "Jurisdictions",
            ["us_federal", "us_ca", "us_ny", "eu", "uk"],
        )
        data_types = st.text_input("Data Types Processed (comma-separated)")
        ai_systems = st.text_input("AI Systems (comma-separated)")
        frameworks = st.text_input("Compliance Frameworks (comma-separated)")
        keywords = st.text_input("Keywords (comma-separated)")
        is_default = st.checkbox("Set as default profile")

        if st.form_submit_button("Create Profile"):
            if not name:
                st.error("Profile name is required")
            else:
                data = {
                    "name": name,
                    "description": description,
                    "industries": [i.strip() for i in industries.split(",") if i.strip()],
                    "jurisdictions": jurisdictions,
                    "data_types_processed": [d.strip() for d in data_types.split(",") if d.strip()],
                    "ai_systems": [a.strip() for a in ai_systems.split(",") if a.strip()],
                    "compliance_frameworks": [f.strip() for f in frameworks.split(",") if f.strip()],
                    "keywords": [k.strip() for k in keywords.split(",") if k.strip()],
                    "is_default": is_default,
                }
                api_client.create_profile(data)
                st.success(f"Profile '{name}' created")
                st.rerun()
