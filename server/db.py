"""SQLite: clientes y registro de envíos por canal (email / SMS / push)."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parent / "app.db"


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS clientes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                email TEXT,
                telefono TEXT,
                timezone TEXT NOT NULL DEFAULT 'UTC',
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS registros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cliente_id INTEGER REFERENCES clientes(id) ON DELETE SET NULL,
                titulo TEXT NOT NULL,
                cuerpo TEXT NOT NULL,
                ok_email INTEGER NOT NULL DEFAULT 0,
                ok_sms INTEGER NOT NULL DEFAULT 0,
                ok_push INTEGER NOT NULL DEFAULT 0,
                detalle TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_registros_cliente ON registros(cliente_id);
            CREATE INDEX IF NOT EXISTS idx_registros_created ON registros(created_at);
            """
        )
        _ensure_cliente_channel_columns(conn)
        conn.commit()


def _ensure_cliente_channel_columns(conn: sqlite3.Connection) -> None:
    names = {row[1] for row in conn.execute("PRAGMA table_info(clientes)").fetchall()}
    alters = [
        ("channel_email", "ALTER TABLE clientes ADD COLUMN channel_email INTEGER NOT NULL DEFAULT 1"),
        ("channel_sms", "ALTER TABLE clientes ADD COLUMN channel_sms INTEGER NOT NULL DEFAULT 1"),
        ("channel_push", "ALTER TABLE clientes ADD COLUMN channel_push INTEGER NOT NULL DEFAULT 1"),
    ]
    for col, sql in alters:
        if col not in names:
            conn.execute(sql)


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {k: row[k] for k in row.keys()}


CO_CC = "57"


def normalize_colombia_mobile_e164(raw: str | None) -> str | None:
    """
    Guarda SMS con prefijo colombiano. Acepta 3123904304, 573123904304 o +573123904304 → +573123904304.
    """
    if not raw:
        return None
    s = "".join(raw.split())
    if not s:
        return None
    if s.startswith("+"):
        rest = "".join(c for c in s[1:] if c.isdigit())
        return f"+{rest}" if rest else None
    digits = "".join(c for c in s if c.isdigit())
    if not digits:
        return None
    if digits.startswith(CO_CC):
        return f"+{digits}"
    return f"+{CO_CC}{digits}"


def create_cliente(
    nombre: str,
    email: str | None,
    telefono: str | None,
    timezone: str,
) -> dict[str, Any]:
    tel_in = (telefono or "").strip() or None
    tel_store = normalize_colombia_mobile_e164(tel_in) if tel_in else None
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO clientes (nombre, email, telefono, timezone, channel_email, channel_sms, channel_push)
            VALUES (?, ?, ?, ?, 1, 1, 1)
            """,
            (nombre.strip(), (email or "").strip() or None, tel_store, timezone),
        )
        conn.commit()
        rid = int(cur.lastrowid)
    return fetch_cliente(rid) or {}


def list_clientes() -> list[dict[str, Any]]:
    with get_conn() as conn:
        rows = conn.execute(
            """
            SELECT id, nombre, email, telefono, timezone,
                   channel_email, channel_sms, channel_push, created_at
            FROM clientes ORDER BY id DESC
            """
        ).fetchall()
    return [row_to_dict(r) for r in rows]


def fetch_cliente(cid: int) -> dict[str, Any] | None:
    with get_conn() as conn:
        row = conn.execute(
            """
            SELECT id, nombre, email, telefono, timezone,
                   channel_email, channel_sms, channel_push, created_at
            FROM clientes WHERE id = ?
            """,
            (cid,),
        ).fetchone()
    return row_to_dict(row) if row else None


def _coerce_channel_flag(v: Any) -> bool:
    if v is None:
        return True
    try:
        return int(v) != 0
    except (TypeError, ValueError):
        return bool(v)


def channels_on_from_row(cli: dict[str, Any]) -> dict[str, bool]:
    return {
        "email": _coerce_channel_flag(cli.get("channel_email")),
        "sms": _coerce_channel_flag(cli.get("channel_sms")),
        "push": _coerce_channel_flag(cli.get("channel_push")),
    }


def update_cliente_canales(cid: int, channels_on: dict[str, bool]) -> dict[str, Any] | None:
    cur = fetch_cliente(cid)
    if cur is None:
        return None
    email = bool(channels_on["email"]) if "email" in channels_on else _coerce_channel_flag(cur.get("channel_email"))
    sms = bool(channels_on["sms"]) if "sms" in channels_on else _coerce_channel_flag(cur.get("channel_sms"))
    push = bool(channels_on["push"]) if "push" in channels_on else _coerce_channel_flag(cur.get("channel_push"))
    with get_conn() as conn:
        conn.execute(
            """
            UPDATE clientes
            SET channel_email = ?, channel_sms = ?, channel_push = ?
            WHERE id = ?
            """,
            (1 if email else 0, 1 if sms else 0, 1 if push else 0, cid),
        )
        conn.commit()
    return fetch_cliente(cid)


def insert_registro(
    *,
    cliente_id: int | None,
    titulo: str,
    cuerpo: str,
    ok_email: int,
    ok_sms: int,
    ok_push: int,
    detalle: str | None,
) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO registros (cliente_id, titulo, cuerpo, ok_email, ok_sms, ok_push, detalle)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (cliente_id, titulo, cuerpo, ok_email, ok_sms, ok_push, detalle),
        )
        conn.commit()
        return int(cur.lastrowid)


def list_registros(limit: int = 50, cliente_id: int | None = None) -> list[dict[str, Any]]:
    limit = min(max(limit, 1), 200)
    with get_conn() as conn:
        if cliente_id is None:
            rows = conn.execute(
                """
                SELECT r.id, r.cliente_id, r.titulo, r.cuerpo, r.ok_email, r.ok_sms, r.ok_push,
                       r.detalle, r.created_at, c.nombre AS cliente_nombre
                FROM registros r
                LEFT JOIN clientes c ON c.id = r.cliente_id
                ORDER BY r.id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT r.id, r.cliente_id, r.titulo, r.cuerpo, r.ok_email, r.ok_sms, r.ok_push,
                       r.detalle, r.created_at, c.nombre AS cliente_nombre
                FROM registros r
                LEFT JOIN clientes c ON c.id = r.cliente_id
                WHERE r.cliente_id = ?
                ORDER BY r.id DESC
                LIMIT ?
                """,
                (cliente_id, limit),
            ).fetchall()
    return [row_to_dict(r) for r in rows]


def canal_ok(rows: list[dict], notes: list[dict], canal: str) -> int:
    by_name = {r["channel"]: r for r in rows}
    r = by_name.get(canal, {})
    sent = bool(r.get("sent"))
    fallo = any(
        n.get("channel") == canal and n.get("ok") is False for n in notes
    )
    return 1 if (sent and not fallo) else 0


def detalle_json(notes: list[dict], rows: list[dict]) -> str:
    return json.dumps({"delivery": notes, "channels": rows}, ensure_ascii=False)
