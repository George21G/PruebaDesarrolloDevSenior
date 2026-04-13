"""Pruebas unitarias — ejercicio 1 (notificaciones, filtros, servicio)."""
from __future__ import annotations

from datetime import datetime
from unittest.mock import patch

import pytest
from zoneinfo import ZoneInfo

from ejercicio_1_notificaciones import (
    ChannelMustBeOnFilter,
    EmailChannel,
    Notification,
    NotificationService,
    PushChannel,
    QuietHoursFilter,
    SMSChannel,
    User,
)


def test_channel_must_be_on_blocks_disabled_sms() -> None:
    f = ChannelMustBeOnFilter()
    user = User(id="1", channels_on={"email": True, "sms": False, "push": True})
    n = Notification(title="t", body="b")
    assert f.allows(EmailChannel(), n, user) is True
    assert f.allows(SMSChannel(), n, user) is False
    assert f.allows(PushChannel(), n, user) is True


def test_quiet_hours_blocks_sms_at_23h_utc() -> None:
    qh = QuietHoursFilter()
    user = User(id="1", channels_on={"sms": True}, timezone="UTC")
    n = Notification(title="t", body="b")
    fixed = datetime(2025, 6, 15, 23, 0, 0, tzinfo=ZoneInfo("UTC"))
    with patch("ejercicio_1_notificaciones.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        assert qh.allows(SMSChannel(), n, user) is False
        assert qh.allows(EmailChannel(), n, user) is True


def test_quiet_hours_allows_sms_at_10h_utc() -> None:
    qh = QuietHoursFilter()
    user = User(id="1", channels_on={"sms": True}, timezone="UTC")
    n = Notification(title="t", body="b")
    fixed = datetime(2025, 6, 15, 10, 0, 0, tzinfo=ZoneInfo("UTC"))
    with patch("ejercicio_1_notificaciones.datetime") as mock_dt:
        mock_dt.now.return_value = fixed
        assert qh.allows(SMSChannel(), n, user) is True


def test_notify_continues_when_one_channel_raises() -> None:
    class BoomEmail(EmailChannel):
        def send(self, notification: Notification) -> bool:
            raise RuntimeError("smtp caído")

    class TrackSMS(SMSChannel):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def send(self, notification: Notification) -> bool:
            self.calls += 1
            return True

    sms = TrackSMS()
    channels = [BoomEmail(), sms]
    NotificationService(channels, []).notify(
        User(id="1", channels_on={"email": True, "sms": True}),
        Notification(title="hola", body="mundo"),
    )
    assert sms.calls == 1


def test_notify_respects_channel_filter() -> None:
    class TrackSMS(SMSChannel):
        def __init__(self) -> None:
            super().__init__()
            self.calls = 0

        def send(self, notification: Notification) -> bool:
            self.calls += 1
            return True

    sms = TrackSMS()
    filters = [ChannelMustBeOnFilter()]
    user = User(id="1", channels_on={"email": True, "sms": False})
    NotificationService([sms], filters).notify(user, Notification(title="t", body="b"))
    assert sms.calls == 0
