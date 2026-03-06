"""Notification dispatch — Email (SMTP) and Slack (webhook)."""

import logging
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from rcm_app.models.impact_assessment import ImpactAssessment
from rcm_app.models.notification import NotificationConfig, NotificationLog
from rcm_app.models.regulatory_update import RegulatoryUpdate

logger = logging.getLogger(__name__)


async def send_email(config: dict, subject: str, body: str) -> None:
    """Send an email via SMTP."""
    host = config["smtp_host"]
    port = config.get("smtp_port", 587)
    username = config.get("smtp_username")
    password = config.get("smtp_password")
    from_email = config.get("from_email", username)
    recipients = config.get("recipients", [])
    use_tls = config.get("use_tls", True)

    if not recipients:
        raise ValueError("No email recipients configured")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "html"))

    with smtplib.SMTP(host, port) as server:
        if use_tls:
            server.starttls()
        if username and password:
            server.login(username, password)
        server.sendmail(from_email, recipients, msg.as_string())

    logger.info("Email sent to %s: %s", recipients, subject)


async def send_slack(config: dict, message: str) -> None:
    """Send a message via Slack webhook."""
    webhook_url = config.get("webhook_url")
    if not webhook_url:
        raise ValueError("No Slack webhook URL configured")

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(webhook_url, json={"text": message})
        response.raise_for_status()

    logger.info("Slack message sent")


async def notify_new_assessments(
    db: Session,
    assessments: list[ImpactAssessment],
) -> int:
    """Send notifications for new assessments that meet threshold criteria.

    Returns the number of notifications sent.
    """
    configs = db.scalars(
        select(NotificationConfig).where(NotificationConfig.enabled.is_(True))
    ).all()

    if not configs:
        return 0

    sent_count = 0
    for config in configs:
        matching = [
            a for a in assessments
            if a.relevance_score >= config.min_relevance_score
            and (config.profile_id is None or a.profile_id == config.profile_id)
        ]

        if not matching:
            continue

        try:
            if config.channel_type == "email":
                subject, body = _format_email_digest(db, matching)
                await send_email(config.config_json, subject, body)
            elif config.channel_type == "slack":
                message = _format_slack_digest(db, matching)
                await send_slack(config.config_json, message)

            _log_notification(db, config, matching, "sent")
            sent_count += 1

        except Exception as e:
            logger.exception("Failed to send %s notification", config.channel_type)
            _log_notification(db, config, matching, "failed", str(e))

    db.commit()
    return sent_count


def _format_email_digest(
    db: Session, assessments: list[ImpactAssessment]
) -> tuple[str, str]:
    """Format assessments into an HTML email digest."""
    high_count = sum(1 for a in assessments if a.traffic_light == "high")
    subject = f"Regulatory Monitor: {len(assessments)} new assessment(s)"
    if high_count:
        subject += f" ({high_count} high impact)"

    rows = []
    for assessment in assessments:
        update = db.get(RegulatoryUpdate, assessment.update_id)
        title = update.title if update else "Unknown"
        color = {"high": "#dc3545", "medium": "#ffc107", "low": "#28a745"}.get(
            assessment.traffic_light, "#6c757d"
        )
        rows.append(
            f"<tr>"
            f'<td style="padding:8px;border-bottom:1px solid #eee">{title}</td>'
            f'<td style="padding:8px;border-bottom:1px solid #eee;text-align:center">'
            f'{assessment.relevance_score}/5</td>'
            f'<td style="padding:8px;border-bottom:1px solid #eee;text-align:center">'
            f'<span style="color:{color};font-weight:bold">'
            f"{assessment.traffic_light.upper()}</span></td>"
            f"</tr>"
        )

    body = (
        f"<h2>Regulatory Change Monitor — New Assessments</h2>"
        f"<p>{len(assessments)} new regulatory development(s) assessed.</p>"
        f'<table style="border-collapse:collapse;width:100%">'
        f"<tr><th>Title</th><th>Relevance</th><th>Impact</th></tr>"
        f"{''.join(rows)}</table>"
    )

    return subject, body


def _format_slack_digest(
    db: Session, assessments: list[ImpactAssessment]
) -> str:
    """Format assessments into a Slack message."""
    high_count = sum(1 for a in assessments if a.traffic_light == "high")
    emoji = {"high": ":red_circle:", "medium": ":large_yellow_circle:", "low": ":large_green_circle:"}

    lines = [f"*Regulatory Change Monitor* — {len(assessments)} new assessment(s)"]
    if high_count:
        lines[0] += f" ({high_count} :red_circle: high impact)"
    lines.append("")

    for assessment in assessments:
        update = db.get(RegulatoryUpdate, assessment.update_id)
        title = update.title if update else "Unknown"
        icon = emoji.get(assessment.traffic_light, ":white_circle:")
        lines.append(f"{icon} *{title}* — Relevance: {assessment.relevance_score}/5")

    return "\n".join(lines)


def _log_notification(
    db: Session,
    config: NotificationConfig,
    assessments: list[ImpactAssessment],
    status: str,
    error: str | None = None,
) -> None:
    """Log a notification attempt."""
    for assessment in assessments:
        log = NotificationLog(
            config_id=config.id,
            assessment_id=assessment.id,
            channel_type=config.channel_type,
            status=status,
            error_message=error[:2000] if error else None,
            sent_at=datetime.now(timezone.utc),
        )
        db.add(log)
