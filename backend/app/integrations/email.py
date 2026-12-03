"""Email sending behind an interface, so the provider can change without touching other code."""

from email.message import EmailMessage
from typing import Protocol

import aiosmtplib

from app.core.config import Settings

SEND_TIMEOUT_SECONDS = 15


class EmailSender(Protocol):
    async def send(self, *, recipient: str, subject: str, body: str) -> None: ...


class SmtpEmailSender:
    """Used with the local mail catcher. An Azure sender is added at deployment."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    async def send(self, *, recipient: str, subject: str, body: str) -> None:
        message = EmailMessage()
        message["From"] = self._settings.mail_from
        message["To"] = recipient
        message["Subject"] = subject
        message.set_content(body)

        password = self._settings.smtp_password
        await aiosmtplib.send(
            message,
            hostname=self._settings.smtp_host,
            port=self._settings.smtp_port,
            username=self._settings.smtp_username,
            password=password.get_secret_value() if password else None,
            start_tls=self._settings.smtp_starttls,
            timeout=SEND_TIMEOUT_SECONDS,
        )
