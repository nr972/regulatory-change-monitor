FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml .
COPY rcm_app/ rcm_app/
COPY rcm_frontend/ rcm_frontend/
COPY data/ data/

RUN pip install --no-cache-dir . && \
    rm -rf /root/.cache/pip

EXPOSE 8000

CMD ["uvicorn", "rcm_app.main:app", "--host", "0.0.0.0", "--port", "8000"]
