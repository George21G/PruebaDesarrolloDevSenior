"""API mínima para demostrar ejercicios 1 y 2 en el front."""
from __future__ import annotations

import json
import logging
import os
import sys
from collections.abc import Iterator
from contextlib import asynccontextmanager
from io import StringIO
from pathlib import Path
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
_SERVER_DIR = Path(__file__).resolve().parent


def _load_env_files() -> None:
    """Carga .env desde varias rutas (por si uvicorn se lanza desde otra carpeta o hay copia del repo)."""
    enc = "utf-8-sig"
    paths: list[Path] = [
        ROOT / ".env",
        _SERVER_DIR / ".env",
        Path.cwd() / ".env",
        Path.cwd() / "server" / ".env",
    ]
    for p in paths:
        if p.is_file():
            load_dotenv(p, encoding=enc, override=True)


_load_env_files()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import db  # noqa: E402

from ejercicio_1_notificaciones import (  # noqa: E402
    ChannelMustBeOnFilter,
    Notification,
    NotificationChannel,
    NotificationService,
    QuietHoursFilter,
    User,
)
from ejercicio_2_pipeline import iter_pipeline_api_events, run_pipeline_api  # noqa: E402
from plantillas_notificacion import (  # noqa: E402
    listar_plantillas,
    render_email,
    render_sms,
)
from real_channels import (  # noqa: E402
    PushDemoChannel,
    SmtpEmailChannel,
    TwilioSmsChannel,
    smtp_ready,
    twilio_ready,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    _load_env_files()
    db.init_db()
    yield


app = FastAPI(title="Prueba técnica — demo", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class Ex1UserIn(BaseModel):
    """Zona horaria por defecto si el cliente no tiene `timezone` en BD. Los canales activos van por cliente (matriz en UI / columnas en `clientes`)."""
    timezone: str = "UTC"


class Ex1NotifIn(BaseModel):
    title: str
    body: str
    plantilla_email: str = "basico"
    plantilla_sms: str = "demo_buen_dia"


class Ex1Body(BaseModel):
    modo: Literal["todos", "seleccion"] = "todos"
    cliente_ids: list[int] = Field(default_factory=list)
    user: Ex1UserIn
    notification: Ex1NotifIn
    sin_restriccion_horaria: bool = Field(
        default=False,
        description="Si True, no aplica horas quietas en SMS (solo pruebas).",
    )


class TraceChannel(NotificationChannel):
    def __init__(self, name: str, sent: list[str], notes: list[dict], detail: str) -> None:
        self.name = name
        self._sent = sent
        self._notes = notes
        self._detail = detail

    def send(self, notification: Notification) -> bool:
        self._sent.append(self.name)
        self._notes.append({"channel": self.name, "ok": True, "detail": self._detail})
        return True


def _env(name: str) -> str | None:
    v = os.environ.get(name)
    return v if v else None


def _env_bool(name: str, *, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    return str(raw).strip().lower() not in ("0", "false", "no", "off", "")


def _env_hour(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or not str(raw).strip():
        return default
    try:
        h = int(str(raw).strip(), 10)
    except ValueError:
        return default
    return max(0, min(23, h))


def sms_quiet_hours_config() -> dict[str, Any]:
    """Horas quietas SMS: antes fijas 22–08; ahora configurables por .env."""
    enabled = _env_bool("SMS_QUIET_HOURS_ENABLED", default=True)
    return {
        "enabled": enabled,
        "start_hour": _env_hour("SMS_QUIET_START_HOUR", 22),
        "end_hour": _env_hour("SMS_QUIET_END_HOUR", 8),
    }


def _build_channels(
    mail_to: str | None,
    sms_dest: str | None,
    sent_names: list[str],
    notes: list[dict],
    *,
    email_subject: str,
    email_body: str,
    email_html: str | None,
    sms_text: str,
    push_preview: str,
) -> list[NotificationChannel]:
    ch: list[NotificationChannel] = []

    if smtp_ready() and mail_to:
        ch.append(
            SmtpEmailChannel(
                sent_names,
                notes,
                to_addr=mail_to,
                subject_override=email_subject,
                body_override=email_body,
                html_override=email_html,
            )
        )
    else:
        ch.append(
            TraceChannel(
                "email",
                sent_names,
                notes,
                "Simulado: falta email del cliente o SMTP_TO en .env, o credenciales SMTP en .env.",
            )
        )

    if twilio_ready() and sms_dest:
        ch.append(
            TwilioSmsChannel(
                sent_names,
                notes,
                to_e164=sms_dest,
                body_override=sms_text,
            )
        )
    else:
        ch.append(
            TraceChannel(
                "sms",
                sent_names,
                notes,
                "Simulado: falta teléfono del cliente en BD o credenciales Twilio.",
            )
        )

    ch.append(PushDemoChannel(sent_names, notes, preview=push_preview))
    return ch


def _notify_one_cliente(
    cli: dict[str, Any],
    user_base: Ex1UserIn,
    notification_in: Ex1NotifIn,
    *,
    sin_restriccion_horaria: bool = False,
) -> dict[str, Any]:
    cliente_id = int(cli["id"])
    nombre = str(cli.get("nombre") or "")
    cli_email = (cli.get("email") or "").strip() or None
    cli_tel = (cli.get("telefono") or "").strip() or None
    mail_to = cli_email or (_env("SMTP_TO") or "").strip() or None
    sms_dest = db.normalize_colombia_mobile_e164(cli_tel) if cli_tel else None
    tz = (cli.get("timezone") or "").strip() or user_base.timezone or "UTC"

    user = User(
        id=str(cliente_id),
        channels_on=db.channels_on_from_row(cli),
        timezone=tz,
    )
    titulo_raw = (notification_in.title or "").strip() or "Aviso"
    mensaje_raw = (notification_in.body or "").strip()
    email_subj, email_body, email_html = render_email(
        notification_in.plantilla_email,
        nombre,
        titulo_raw,
        mensaje_raw,
    )
    sms_rendered = render_sms(
        notification_in.plantilla_sms,
        nombre,
        titulo_raw,
        mensaje_raw,
    )
    notification = Notification(title=titulo_raw, body=mensaje_raw)
    smtp_ok = smtp_ready()
    usa_smtp_real = bool(smtp_ok and mail_to)

    sent_names: list[str] = []
    notes: list[dict] = []
    channels = _build_channels(
        mail_to,
        sms_dest,
        sent_names,
        notes,
        email_subject=email_subj,
        email_body=email_body,
        email_html=email_html,
        sms_text=sms_rendered,
        push_preview=sms_rendered,
    )
    filters = [ChannelMustBeOnFilter()]
    qh = sms_quiet_hours_config()
    if qh["enabled"] and not sin_restriccion_horaria:
        filters.append(
            QuietHoursFilter(
                start_hour=int(qh["start_hour"]),
                end_hour=int(qh["end_hour"]),
            )
        )
    NotificationService(channels, filters).notify(user, notification)

    rows: list[dict] = []
    for ch in channels:
        allowed = all(f.allows(ch, notification, user) for f in filters)
        was_sent = ch.name in sent_names
        rows.append(
            {
                "channel": ch.name,
                "sent": was_sent,
                "allowed_by_filters": allowed,
            }
        )

    ok_e = db.canal_ok(rows, notes, "email")
    ok_s = db.canal_ok(rows, notes, "sms")
    ok_p = db.canal_ok(rows, notes, "push")
    rid = db.insert_registro(
        cliente_id=cliente_id,
        titulo=notification_in.title,
        cuerpo=notification_in.body,
        ok_email=ok_e,
        ok_sms=ok_s,
        ok_push=ok_p,
        detalle=db.detalle_json(notes, rows),
    )

    motivo_simulado: str | None = None
    if not usa_smtp_real:
        if not smtp_ok:
            motivo_simulado = "Falta SMTP_* en .env (reinicia uvicorn)."
        elif not mail_to:
            motivo_simulado = "Este cliente no tiene email y no hay SMTP_TO en .env."

    return {
        "cliente_id": cliente_id,
        "cliente_nombre": nombre,
        "registro_id": rid,
        "channels": rows,
        "order_sent": sent_names,
        "delivery": notes,
        "meta": {
            "destino_email": mail_to,
            "destino_sms": sms_dest,
            "smtp_configurado": smtp_ok,
            "correo_por_smtp_real": usa_smtp_real,
            "motivo_email_simulado": motivo_simulado,
            "sin_restriccion_horaria": sin_restriccion_horaria,
        },
    }


@app.post("/api/ex1/notify")
def ex1_notify(body: Ex1Body):
    if body.modo == "seleccion" and not body.cliente_ids:
        raise HTTPException(
            status_code=400,
            detail="En modo 'seleccion' indica al menos un cliente_id o usa modo 'todos'.",
        )

    if body.modo == "todos":
        targets = db.list_clientes()
    else:
        targets = []
        for cid in body.cliente_ids:
            c = db.fetch_cliente(cid)
            if c is None:
                raise HTTPException(status_code=404, detail=f"Cliente id={cid} no encontrado")
            targets.append(c)

    if not targets:
        raise HTTPException(
            status_code=400,
            detail="No hay clientes. Registra clientes antes de enviar notificaciones.",
        )

    resultados = [
        _notify_one_cliente(
            cli,
            body.user,
            body.notification,
            sin_restriccion_horaria=body.sin_restriccion_horaria,
        )
        for cli in targets
    ]
    return {"resultados": resultados, "total": len(resultados)}


def _smtp_vars_ok() -> dict[str, bool]:
    keys = ("SMTP_HOST", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM")
    return {k: bool((_env(k) or "").strip()) for k in keys}


@app.get("/api/ex1/providers")
def ex1_providers():
    env_server = _SERVER_DIR / ".env"
    env_root = ROOT / ".env"
    return {
        "smtp_ready": smtp_ready(),
        "smtp_variables_presentes": _smtp_vars_ok(),
        "archivos_env": {
            "server_env_existe": env_server.is_file(),
            "server_env_ruta": str(env_server),
            "raiz_env_existe": env_root.is_file(),
            "raiz_env_ruta": str(env_root),
        },
        "smtp_optional_fallback_to": bool(_env("SMTP_TO")),
        "twilio_ready": twilio_ready(),
        "push": "demo_channel_explica_fcm_apns_webpush",
        "sms_quiet_hours": sms_quiet_hours_config(),
    }


@app.get("/api/ex1/plantillas")
def ex1_plantillas():
    return listar_plantillas()


class ClienteCreate(BaseModel):
    nombre: str
    email: str | None = None
    telefono: str | None = None
    timezone: str = "UTC"


class ClienteCanalesPatch(BaseModel):
    """Actualiza qué canales están habilitados para ese cliente (checkboxes de la matriz)."""
    channels_on: dict[str, bool]


@app.get("/api/clientes")
def api_list_clientes():
    return db.list_clientes()


@app.post("/api/clientes")
def api_create_cliente(c: ClienteCreate):
    if not c.nombre.strip():
        raise HTTPException(status_code=400, detail="nombre requerido")
    return db.create_cliente(c.nombre, c.email, c.telefono, c.timezone)


@app.patch("/api/clientes/{cliente_id}/canales")
def api_patch_cliente_canales(cliente_id: int, body: ClienteCanalesPatch):
    allowed = {"email", "sms", "push"}
    if not body.channels_on or not set(body.channels_on.keys()).issubset(allowed):
        raise HTTPException(
            status_code=400,
            detail="channels_on debe incluir solo claves: email, sms, push.",
        )
    row = db.update_cliente_canales(cliente_id, body.channels_on)
    if row is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return row


@app.get("/api/clientes/{cliente_id}")
def api_get_cliente(cliente_id: int):
    row = db.fetch_cliente(cliente_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return row


@app.get("/api/registros")
def api_list_registros(limit: int = 50, cliente_id: int | None = None):
    return db.list_registros(limit=limit, cliente_id=cliente_id)


class Ex2Body(BaseModel):
    claims: list[dict]


def _ex2_format_filter_log(transformed: list[dict]) -> str:
    """Texto legible para el cuadro de log: qué rutas se quitaron por vacío/null por siniestro."""
    blocks: list[str] = []
    for row in transformed:
        meta = row.get("meta") if isinstance(row.get("meta"), dict) else {}
        vacios = meta.get("vacios_omitidos") or []
        if not vacios:
            continue
        sid = row.get("idSiniestro", "?")
        lines = "\n".join(f"  • {p}" for p in vacios)
        blocks.append(f"idSiniestro={sid} ({len(vacios)} campo(s)):\n{lines}")
    if not blocks:
        return ""
    return (
        "Filtrado de vacíos (strings \"\" y null eliminados en todo el JSON):\n\n" + "\n\n".join(blocks)
    )


@app.post("/api/ex2/pipeline")
def ex2_pipeline(body: Ex2Body):
    buf = StringIO()
    h = logging.StreamHandler(buf)
    h.setFormatter(logging.Formatter("%(message)s"))
    err = logging.getLogger("pipeline.errors")
    err.addHandler(h)
    err.setLevel(logging.ERROR)
    try:
        transformed_claims, windows = run_pipeline_api(body.claims)
        err_part = buf.getvalue().strip()
        filter_part = _ex2_format_filter_log(transformed_claims)
        if err_part and filter_part:
            error_log = f"=== Errores ===\n{err_part}\n\n=== Detalle del filtrado ===\n{filter_part}"
        elif err_part:
            error_log = err_part
        elif filter_part:
            error_log = filter_part
        else:
            error_log = "(sin errores ni campos vacíos que filtrar en los siniestros que pasaron el pipeline)"
        return {
            "transformed_claims": transformed_claims,
            "windows": windows,
            "error_log": error_log,
        }
    finally:
        err.removeHandler(h)


@app.post("/api/ex2/pipeline/stream")
def ex2_pipeline_stream(body: Ex2Body):
    """
    Mismo pipeline en un solo barrido perezoso: NDJSON (una línea JSON por evento).
    No acumula los claims en el servidor salvo lo que serializa cada línea; al final envía
    ``pipeline_errors`` (buffer del logger). El detalle agregado de vacíos del endpoint
    JSON único sigue en ``POST /api/ex2/pipeline`` (allí se arma el texto con todos los claims).
    """

    def ndjson_chunks() -> Iterator[bytes]:
        buf = StringIO()
        h = logging.StreamHandler(buf)
        h.setFormatter(logging.Formatter("%(message)s"))
        err = logging.getLogger("pipeline.errors")
        err.addHandler(h)
        err.setLevel(logging.ERROR)
        try:
            for kind, payload in iter_pipeline_api_events(body.claims):
                line = json.dumps({"kind": kind, "data": payload}, ensure_ascii=False) + "\n"
                yield line.encode("utf-8")
            err_part = buf.getvalue().strip()
            tail = json.dumps(
                {"kind": "pipeline_errors", "data": err_part or None},
                ensure_ascii=False,
            ) + "\n"
            yield tail.encode("utf-8")
        finally:
            err.removeHandler(h)

    return StreamingResponse(ndjson_chunks(), media_type="application/x-ndjson")


@app.get("/api/health")
def health():
    return {"ok": True}
