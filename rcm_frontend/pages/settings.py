"""Settings page — notifications, scheduler, configuration."""

import streamlit as st

from rcm_frontend import api_client


def render():
    st.title("Settings")

    # Scheduler section
    st.subheader("Scheduler")
    try:
        status = api_client.get_scheduler_status()
        running = status.get("running", False)

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Status:** {'Running' if running else 'Stopped'}")
            if status.get("next_run"):
                st.markdown(f"**Next run:** {status['next_run'][:19]}")
        with col2:
            if running:
                if st.button("Stop Scheduler"):
                    api_client.stop_scheduler()
                    st.rerun()
            else:
                if st.button("Start Scheduler"):
                    api_client.start_scheduler()
                    st.rerun()
    except Exception:
        st.warning("Could not connect to API to get scheduler status.")

    st.markdown("---")

    # Notification configs
    st.subheader("Notification Channels")
    try:
        configs = api_client.list_notification_configs()
        if configs:
            for c in configs:
                st.markdown(
                    f"**{c['channel_type'].upper()}** "
                    f"({'Enabled' if c['enabled'] else 'Disabled'}) "
                    f"— min relevance: {c['min_relevance_score']}/5"
                )
                if st.button("Test", key=f"test_notif_{c['id']}"):
                    try:
                        result = api_client.test_notification(c["id"])
                        st.success(f"Test {result.get('status', 'sent')}!")
                    except Exception as e:
                        st.error(f"Test failed: {e}")
        else:
            st.info("No notification channels configured.")
    except Exception:
        st.info("Could not load notification configs.")

    # Add notification config
    st.markdown("---")
    st.subheader("Add Notification Channel")

    channel = st.selectbox("Channel Type", ["email", "slack"])

    if channel == "email":
        with st.form("email_config"):
            smtp_host = st.text_input("SMTP Host")
            smtp_port = st.number_input("SMTP Port", value=587, min_value=1)
            smtp_user = st.text_input("SMTP Username")
            smtp_pass = st.text_input("SMTP Password", type="password")
            from_email = st.text_input("From Email")
            recipients = st.text_input("Recipients (comma-separated)")
            min_relevance = st.slider("Min Relevance Score to Notify", 1, 5, 3)

            if st.form_submit_button("Add Email Channel"):
                data = {
                    "channel_type": "email",
                    "config_json": {
                        "smtp_host": smtp_host,
                        "smtp_port": smtp_port,
                        "smtp_username": smtp_user,
                        "smtp_password": smtp_pass,
                        "from_email": from_email,
                        "recipients": [r.strip() for r in recipients.split(",") if r.strip()],
                        "use_tls": True,
                    },
                    "min_relevance_score": min_relevance,
                }
                api_client.create_notification_config(data)
                st.success("Email channel added")
                st.rerun()

    elif channel == "slack":
        with st.form("slack_config"):
            webhook_url = st.text_input("Slack Webhook URL")
            min_relevance = st.slider("Min Relevance Score to Notify", 1, 5, 3)

            if st.form_submit_button("Add Slack Channel"):
                data = {
                    "channel_type": "slack",
                    "config_json": {"webhook_url": webhook_url},
                    "min_relevance_score": min_relevance,
                }
                api_client.create_notification_config(data)
                st.success("Slack channel added")
                st.rerun()

    # Fetch history
    st.markdown("---")
    st.subheader("Recent Fetch Runs")
    try:
        runs = api_client.list_fetch_runs(limit=10)
        if runs:
            for r in runs:
                status_icon = {"completed": "ok", "failed": "x", "running": "..."}.get(
                    r["status"], "?"
                )
                st.markdown(
                    f"**{r['started_at'][:19]}** — {r['status']} "
                    f"| Found: {r['updates_found']} | New: {r['updates_new']}"
                )
                if r.get("error_message"):
                    st.caption(f"Error: {r['error_message'][:200]}")
        else:
            st.info("No fetch runs yet.")
    except Exception:
        st.info("Could not load fetch history.")
