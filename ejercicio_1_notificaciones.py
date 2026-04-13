"""Ejercicio 1 — Sistema de notificaciones (OOP, SOLID, filtros plug-in)."""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, time
from typing import Any

from zoneinfo import ZoneInfo

logger = logging.getLogger(__name__)


@dataclass
class User:
    id: str
    channels_on: dict[str, bool] = field(default_factory=dict)
    timezone: str = "UTC"


@dataclass
class Notification:
    title: str
    body: str
    meta: dict[str, Any] = field(default_factory=dict)


class NotificationChannel(ABC):
    name: str = "channel"

    @abstractmethod
    def send(self, notification: Notification) -> bool:
        ...

    def is_enabled_for(self, user: User) -> bool:
        return user.channels_on.get(self.name, True)


class EmailChannel(NotificationChannel):
    name = "email"

    def send(self, notification: Notification) -> bool:
        return True


class SMSChannel(NotificationChannel):
    name = "sms"

    def send(self, notification: Notification) -> bool:
        return True


class PushChannel(NotificationChannel):
    name = "push"

    def send(self, notification: Notification) -> bool:
        return True


class NotificationFilter(ABC):
    @abstractmethod
    def allows(
        self, channel: NotificationChannel, notification: Notification, user: User
    ) -> bool:
        ...


class ChannelMustBeOnFilter(NotificationFilter):
    """Filtro 1: no enviar si el usuario desactivó ese canal."""

    def allows(
        self, channel: NotificationChannel, notification: Notification, user: User
    ) -> bool:
        return channel.is_enabled_for(user)


class QuietHoursFilter(NotificationFilter):
    """
    No enviar en ciertos canales entre start_hour y end_hour (hora local del usuario).
    Por defecto SMS 22:00–08:00. start > end interpreta el tramo que cruza medianoche.
    No distingue día de la semana (mismo criterio sábado, domingo, etc.).
    """

    def __init__(
        self,
        *,
        channel_names: frozenset[str] = frozenset({"sms"}),
        start_hour: int = 22,
        end_hour: int = 8,
    ):
        self.channel_names = channel_names
        self.start_hour = start_hour
        self.end_hour = end_hour

    def _quiet_now(self, user: User) -> bool:
        tz = ZoneInfo(user.timezone)
        now = datetime.now(tz).time()
        s, e = time(self.start_hour, 0), time(self.end_hour, 0)
        if s > e:
            return now >= s or now < e
        return s <= now < e

    def allows(
        self, channel: NotificationChannel, notification: Notification, user: User
    ) -> bool:
        if channel.name not in self.channel_names:
            return True
        return not self._quiet_now(user)


class NotificationService:
    def __init__(
        self,
        channels: list[NotificationChannel],
        filters: list[NotificationFilter],
    ):
        self._channels = channels
        self._filters = filters

    def notify(self, user: User, notification: Notification) -> None:
        for ch in self._channels:
            if not all(f.allows(ch, notification, user) for f in self._filters):
                continue
            try:
                ch.send(notification)
            except Exception:
                logger.exception("canal %s falló; se siguen los demás", ch.name)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    demo_user = User(
        id="1",
        channels_on={"email": True, "sms": True, "push": True},
        timezone="UTC",
    )
    demo_notification = Notification(title="Demo ejercicio 1", body="Email, SMS y push en un solo flujo.")
    demo_channels: list[NotificationChannel] = [
        EmailChannel(),
        SMSChannel(),
        PushChannel(),
    ]
    demo_filters: list[NotificationFilter] = [
        ChannelMustBeOnFilter(),
        QuietHoursFilter(),
    ]
    NotificationService(demo_channels, demo_filters).notify(demo_user, demo_notification)
    print("OK: notify recorrió email → sms → push (send stub en cada uno).")
