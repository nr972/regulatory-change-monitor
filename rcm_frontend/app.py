"""Regulatory Change Monitor — Streamlit Frontend."""

import streamlit as st
import streamlit.components.v1 as components

from rcm_frontend import api_client

st.set_page_config(
    page_title="Regulatory Change Monitor",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Shutdown gate ────────────────────────────────────────────────────
# If a shutdown was triggered, replace the entire page with a static
# HTML message and stop all further Streamlit rendering.  The HTML
# takes over the parent document so Streamlit's websocket-reconnect
# toasts never appear.
if st.session_state.get("_shutdown_triggered"):
    _SHUTDOWN_HTML = """
    <script>
      // Replace the entire document so Streamlit's reconnect UI
      // never gets a chance to render.
      document.open();
      document.write(`
        <!DOCTYPE html>
        <html>
        <head><title>App Shut Down</title></head>
        <body style="display:flex;align-items:center;justify-content:center;
                     height:100vh;margin:0;font-family:system-ui,sans-serif;
                     background:#f8f9fa;color:#333;">
          <div style="text-align:center;max-width:480px;padding:2rem;">
            <h1 style="font-size:1.6rem;margin-bottom:.75rem;">
              App has been shut down.
            </h1>
            <p style="color:#666;">
              All services have been stopped. You can close this tab.
            </p>
          </div>
        </body>
        </html>
      `);
      document.close();
    </script>
    """
    components.html(_SHUTDOWN_HTML, height=600)
    st.stop()

# ── Sidebar ──────────────────────────────────────────────────────────
st.sidebar.title("Regulatory Change Monitor")
st.sidebar.markdown("---")

page = st.sidebar.radio(
    "Navigate",
    [
        "Dashboard",
        "Regulatory Updates",
        "Impact Assessments",
        "Company Profiles",
        "Sources",
        "Settings",
    ],
)

# Display mode selector in sidebar
st.sidebar.markdown("---")
display_mode = st.sidebar.selectbox(
    "Display Mode",
    ["Multi-Dimensional", "Simple (1-5)", "Traffic Light"],
    index=0,
)
display_mode_map = {
    "Multi-Dimensional": "multi_dimensional",
    "Simple (1-5)": "simple",
    "Traffic Light": "traffic_light",
}
st.session_state["display_mode"] = display_mode_map[display_mode]

# Shutdown button at the bottom of the sidebar
st.sidebar.markdown("---")
if st.sidebar.button("Shutdown App"):
    try:
        api_client.request_shutdown()
    except Exception:
        pass  # Server may drop the connection during shutdown — that's fine
    st.session_state["_shutdown_triggered"] = True
    st.rerun()

# ── Page routing ─────────────────────────────────────────────────────
if page == "Dashboard":
    from rcm_frontend.pages.dashboard import render
    render()
elif page == "Regulatory Updates":
    from rcm_frontend.pages.updates import render
    render()
elif page == "Impact Assessments":
    from rcm_frontend.pages.assessments import render
    render()
elif page == "Company Profiles":
    from rcm_frontend.pages.profiles import render
    render()
elif page == "Sources":
    from rcm_frontend.pages.sources import render
    render()
elif page == "Settings":
    from rcm_frontend.pages.settings import render
    render()
