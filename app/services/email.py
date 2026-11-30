from __future__ import annotations

import httpx

from app.config import get_settings


class EmailService:
    """Transactional email sender powered by Resend (free tier: 100/day, 3,000/month)."""

    async def send_rsvp_confirmation(
        self,
        *,
        to_email: str | None,
        member_name: str,
        event_title: str,
        venue: str,
        guest_count: int,
    ) -> bool:
        settings = get_settings()
        if not to_email or not settings.resend_api_key:
            return False

        payload = {
            "from": settings.resend_from_email,
            "to": [to_email],
            "subject": f"RSVP Confirmed: {event_title} — JNVP Palair Alumni",
            "html": (
                f"<p>Dear {member_name},</p>"
                f"<p>Your RSVP for <strong>{event_title}</strong> at {venue} is confirmed "
                f"(additional guests: {guest_count}).</p>"
                "<p>Together Forever,<br/>JNVP Palair Alumni Association</p>"
            ),
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json=payload,
            )
            return resp.status_code in (200, 201, 202)


_email_service = EmailService()


def get_email_service() -> EmailService:
    return _email_service
