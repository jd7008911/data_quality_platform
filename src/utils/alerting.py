import httpx
from src.config import get_settings
from src.utils.logging import get_logger

logger = get_logger(__name__)
settings = get_settings()


async def send_slack_alert(message: str, channel: str = "#data-quality") -> bool:
    if not settings.slack_webhook_url:
        logger.warning("Slack webhook URL not configured, skipping alert")
        return False

    payload = {"channel": channel, "text": message}
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(settings.slack_webhook_url, json=payload, timeout=10.0)
            resp.raise_for_status()
            return True
        except httpx.HTTPError as e:
            logger.error("Failed to send Slack alert", error=str(e))
            return False


async def send_pagerduty_alert(
    summary: str, severity: str = "warning", source: str = "data-quality-platform"
) -> bool:
    if not settings.pagerduty_api_key:
        logger.warning("PagerDuty API key not configured, skipping alert")
        return False

    payload = {
        "routing_key": settings.pagerduty_api_key,
        "event_action": "trigger",
        "payload": {
            "summary": summary,
            "severity": severity,
            "source": source,
        },
    }
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                "https://events.pagerduty.com/v2/enqueue",
                json=payload,
                timeout=10.0,
            )
            resp.raise_for_status()
            return True
        except httpx.HTTPError as e:
            logger.error("Failed to send PagerDuty alert", error=str(e))
            return False
