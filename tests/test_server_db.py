"""Pruebas unitarias — utilidades de BD usadas por la demo (sin levantar FastAPI)."""
from __future__ import annotations

import sys
from pathlib import Path

# server/ como path para `import db`
_SERVER = Path(__file__).resolve().parent.parent / "server"
if str(_SERVER) not in sys.path:
    sys.path.insert(0, str(_SERVER))

import pytest

import db as db_mod  # noqa: E402


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("3123904304", "+573123904304"),
        ("573123904304", "+573123904304"),
        ("+57 312 390 4304", "+573123904304"),
        ("", None),
        (None, None),
    ],
)
def test_normalize_colombia_mobile_e164(raw: str | None, expected: str | None) -> None:
    assert db_mod.normalize_colombia_mobile_e164(raw) == expected
