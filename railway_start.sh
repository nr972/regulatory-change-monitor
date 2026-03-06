#!/usr/bin/env bash
set -e

# Start API in background
uvicorn rcm_app.main:app --host 0.0.0.0 --port 8000 &

# Wait for API
sleep 3

# Start Streamlit frontend
RCM_API_URL="http://localhost:8000" streamlit run rcm_frontend/app.py \
    --server.port 8501 \
    --server.headless true \
    --browser.gatherUsageStats false \
    --server.address 0.0.0.0
