"""Canales opcionales con envío real (SMTP, Twilio). El ej. 1 del repo sigue siendo educativo; esto es solo para la demo."""
from __future__ import annotations

import base64
import os
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage
from typing import Any

from ejercicio_1_notificaciones import Notification, NotificationChannel


def _env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name, default)
    return v if v else None


class SmtpEmailChannel(NotificationChannel):
    name = "email"

    def __init__(
        self,
        sent: list[str],
        notes: list[dict[str, Any]],
        *,
        to_addr: str,
        subject_override: str | None = None,
        body_override: str | None = None,
        html_override: str | None = None,
    ) -> None:
        self._sent = sent
        self._notes = notes
        self._to = to_addr
        self._subject_override = subject_override
        self._body_override = body_override
        self._html_override = html_override
        self._host = (_env("SMTP_HOST") or "").strip()
        self._port = int((_env("SMTP_PORT") or "587").strip())
        self._user = (_env("SMTP_USER") or "").strip()
        self._password = (_env("SMTP_PASSWORD") or "").strip()
        self._from = (_env("SMTP_FROM") or "").strip() or self._user
        ssl_flag = (_env("SMTP_SSL") or "").lower() in ("1", "true", "yes")
        self._use_ssl = ssl_flag or self._port == 465

    def send(self, notification: Notification) -> bool:
        subj = self._subject_override if self._subject_override is not None else notification.title
        body = self._body_override if self._body_override is not None else notification.body
        msg = EmailMessage()
        msg["Subject"] = subj
        msg["From"] = self._from
        msg["To"] = self._to
        msg.set_content(body, subtype="plain", charset="utf-8")
        if self._html_override:
            msg.add_alternative(self._html_override, subtype="html", charset="utf-8")
        try:
            if self._use_ssl:
                with smtplib.SMTP_SSL(self._host, self._port, timeout=30) as smtp:
                    smtp.login(self._user, self._password)
                    smtp.send_message(msg)
            else:
                with smtplib.SMTP(self._host, self._port, timeout=30) as smtp:
                    smtp.starttls()
                    smtp.login(self._user, self._password)
                    smtp.send_message(msg)
        except Exception as e:
            self._notes.append(
                {"channel": self.name, "ok": False, "detail": f"SMTP error: {e}"}
            )
            raise
        self._sent.append(self.name)
        self._notes.append(
            {"channel": self.name, "ok": True, "detail": f"Correo enviado a {self._to}"}
        )
        return True


class TwilioSmsChannel(NotificationChannel):
    name = "sms"

    def __init__(
        self,
        sent: list[str],
        notes: list[dict[str, Any]],
        *,
        to_e164: str,
        body_override: str | None = None,
    ) -> None:
        self._sent = sent
        self._notes = notes
        self._to = to_e164
        self._body_override = body_override
        self._sid = _env("TWILIO_ACCOUNT_SID") or ""
        self._token = _env("TWILIO_AUTH_TOKEN") or ""
        self._from = _env("TWILIO_FROM_NUMBER") or ""

    def send(self, notification: Notification) -> bool:
        if self._body_override is not None:
            body = self._body_override[:1600]
        else:
            body = f"{notification.title}\n{notification.body}"[:1600]
        url = f"https://api.twilio.com/2010-04-01/Accounts/{self._sid}/Messages.json"
        data = urllib.parse.urlencode(
            {"To": self._to, "From": self._from, "Body": body}
        ).encode()
        req = urllib.request.Request(
            url,
            data=data,
            method="POST",
            headers={
                "Authorization": "Basic "
                + base64.b64encode(f"{self._sid}:{self._token}".encode()).decode()
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
        except urllib.error.HTTPError as e:
            err_body = e.read().decode(errors="replace")
            self._notes.append(
                {
                    "channel": self.name,
                    "ok": False,
                    "detail": f"Twilio HTTP {e.code}: {err_body[:200]}",
                }
            )
            raise
        self._sent.append(self.name)
        self._notes.append(
            {"channel": self.name, "ok": True, "detail": f"SMS enviado a {self._to}"}
        )
        return True


class PushDemoChannel(NotificationChannel):
    """
    Push = notificación que el proveedor (FCM / APNs / Web Push) entrega al dispositivo
    aunque la app no esté abierta. Aquí no hay token de dispositivo: solo dejamos constancia.
    """

    name = "push"

    def __init__(
        self,
        sent: list[str],
        notes: list[dict[str, Any]],
        *,
        preview: str | None = None,
    ) -> None:
        self._sent = sent
        self._notes = notes
        self._preview = preview

    def send(self, notification: Notification) -> bool:
        self._sent.append(self.name)
        base = (
            "Simulado: en producción se llamaría a FCM (Android), APNs (iOS) o "
            "Web Push (navegador) con el token del usuario."
        )
        snip = (self._preview or "").strip()
        if snip:
            short = snip[:200] + ("…" if len(snip) > 200 else "")
            detail = f"{base} Vista previa: {short}"
        else:
            detail = base
        self._notes.append(
            {
                "channel": self.name,
                "ok": True,
                "detail": detail,
            }
        )
        return True


def smtp_ready() -> bool:
    """Credenciales SMTP; el destinatario viene del cliente en BD o de SMTP_TO en .env."""
    return all(((_env(x) or "").strip() for x in ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")))


def twilio_ready() -> bool:
    """Credenciales Twilio; el destino es el teléfono del cliente en BD (E.164)."""
    return all(
        _env(x) for x in ("TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_FROM_NUMBER")
    )
