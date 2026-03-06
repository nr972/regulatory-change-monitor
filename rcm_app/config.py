from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    app_name: str = "Regulatory Change Monitor"
    database_url: str = "sqlite:///data/rcm.db"
    api_prefix: str = "/api"

    # Optional — LLM features degrade gracefully without this
    anthropic_api_key: str | None = None

    # Scraping defaults
    scrape_timeout_seconds: int = 30
    scrape_max_concurrent: int = 5
    scrape_user_agent: str = "RegulatoryChangeMonitor/0.1 (legal-compliance-tool)"

    # Scheduler
    scheduler_enabled: bool = False
    scheduler_interval_minutes: int = 360

    # Notifications — Email
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: str | None = None
    smtp_from_email: str | None = None
    smtp_use_tls: bool = True
    notification_email_recipients: list[str] = []

    # Notifications — Slack
    slack_webhook_url: str | None = None

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}


settings = Settings()
