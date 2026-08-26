from abc import ABC, abstractmethod
import httpx

from app.core.config import settings


class EmailSender(ABC):
    @abstractmethod
    def send(self, *, to: str, subject: str, body: str) -> None: ...


class ConsoleEmailSender(EmailSender):
    def send(self, *, to: str, subject: str, body: str) -> None:
        print(f"\n--- EMAIL to {to} ---\nSubject: {subject}\n\n{body}\n---\n")

class ResendEmailSender(EmailSender):
    """Sends real email via the Resend API."""

    def __init__(self, api_key: str, from_email: str) -> None:
        self._api_key = api_key
        self._from_email = from_email

    def send(self, *, to: str, subject: str, body: str) -> None:
        response = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {self._api_key}"},
            json={
                "from": self._from_email,
                "to": [to],
                "subject": subject,
                "text": body,
            },
            timeout=10.0,
        )
        response.raise_for_status()


def _build_default_sender() -> EmailSender:
    if settings.resend_api_key:
        return ResendEmailSender(
            api_key=settings.resend_api_key, from_email=settings.email_from
        )
    return ConsoleEmailSender()


default_email_sender: EmailSender = ConsoleEmailSender()