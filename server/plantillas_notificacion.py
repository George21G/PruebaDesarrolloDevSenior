"""Plantillas de correo y SMS para la demo. Correo: {nombre}, {titulo}, {mensaje}. SMS: solo {nombre}."""
from __future__ import annotations

import html as html_module
from typing import Any, TypedDict


class _EmailTpl(TypedDict):
    id: str
    label: str
    subject: str
    body: str
    html: str


class _SmsTpl(TypedDict):
    id: str
    label: str
    text: str


CORREO_PIE_PRUEBA_TECNICA = """El presente correo hace parte de una prueba técnica de desarrollo, cuyo objetivo es demostrar el funcionamiento de un sistema de notificaciones mediante el envío de mensajes a través de correo electrónico.

A nivel técnico, este correo ha sido enviado utilizando el protocolo SMTP (Simple Mail Transfer Protocol), que es el estándar para la transmisión de correos electrónicos en redes IP. El proceso de envío funciona de la siguiente manera:

La aplicación genera el contenido del mensaje (asunto, cuerpo, destinatario, etc.).
Se establece una conexión con un servidor SMTP configurado (por ejemplo, Gmail, Outlook o un servidor propio).
El cliente SMTP se autentica en el servidor utilizando credenciales seguras (usuario y contraseña o tokens).
Una vez autenticado, se realiza el envío del mensaje al servidor SMTP.
El servidor SMTP se encarga de enrutar el correo hacia el servidor del destinatario mediante consultas DNS (registros MX).
Finalmente, el servidor de destino entrega el mensaje al buzón del usuario.

Adicionalmente, este tipo de implementación puede incluir configuraciones como:

Uso de cifrado TLS/SSL para asegurar la comunicación.
Manejo de colas para envío masivo de correos.
Reintentos automáticos en caso de fallo.
Aplicación de filtros o reglas antes del envío.

Este mensaje confirma que la integración con el servicio de correo está funcionando correctamente dentro del sistema.

Quedo atento a cualquier comentario o validación.

Saludos cordiales,"""


def _pie_html() -> str:
    return html_module.escape(CORREO_PIE_PRUEBA_TECNICA, quote=False).replace("\n", "<br />\n")


_HTML_BASICO = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width"/></head>
<body style="margin:0;padding:0;background:#eef2ff;font-family:'Segoe UI',system-ui,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#eef2ff;padding:28px 12px;">
<tr><td align="center">
<table role="presentation" width="560" cellpadding="0" cellspacing="0" style="max-width:560px;background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 12px 40px rgba(37,99,235,0.18);">
<tr><td style="background:#2563eb;padding:22px 26px;">
<p style="margin:0;color:#fff;font-size:17px;font-weight:700;letter-spacing:0.02em;">{titulo}</p>
</td></tr>
<tr><td style="padding:28px 26px 8px;">
<p style="margin:0 0 18px;font-size:16px;color:#0f172a;">Hola <strong style="color:#1d4ed8;">{nombre}</strong>,</p>
<div style="font-size:15px;line-height:1.7;color:#334155;">{mensaje}</div>
</td></tr>
<tr><td style="padding:22px 26px 8px;border-top:1px solid #e2e8f0;">
<div style="font-size:12px;line-height:1.65;color:#64748b;">{pie_informativo}</div>
</td></tr>
<tr><td style="padding:8px 26px 26px;">
<p style="margin:16px 0 0;font-size:11px;color:#94a3b8;">Prueba técnica — notificaciones por correo</p>
</td></tr>
</table></td></tr></table></body></html>"""

_HTML_FORMAL = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width"/></head>
<body style="margin:0;padding:0;background:#f5f5f4;font-family:Georgia,'Times New Roman',serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f4;padding:32px 12px;">
<tr><td align="center">
<table role="presentation" width="580" cellpadding="0" cellspacing="0" style="max-width:580px;background:#fffaf5;border-left:6px solid #1c1917;box-shadow:0 2px 12px rgba(0,0,0,0.06);">
<tr><td style="padding:28px 32px 8px;border-bottom:1px solid #d6d3d1;">
<p style="margin:0 0 6px;font-size:11px;letter-spacing:0.2em;text-transform:uppercase;color:#78716c;">{titulo}</p>
<p style="margin:0;font-size:13px;color:#57534e;">Comunicación formal</p>
</td></tr>
<tr><td style="padding:26px 32px;">
<p style="margin:0 0 20px;font-size:16px;color:#292524;">Estimado/a <strong>{nombre}</strong>:</p>
<div style="font-size:15px;line-height:1.75;color:#44403c;">{mensaje}</div>
<p style="margin:28px 0 0;font-size:15px;color:#44403c;">Cordial saludo.</p>
</td></tr>
<tr><td style="padding:22px 32px 24px;background:#fafaf9;border-top:1px solid #e7e5e4;">
<div style="font-size:12px;line-height:1.7;color:#57534e;">{pie_informativo}</div>
<p style="margin:18px 0 0;font-size:11px;color:#a8a29e;">Documento generado automáticamente — prueba de desarrollo</p>
</td></tr>
</table></td></tr></table></body></html>"""

_HTML_SOLO = """<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width"/></head>
<body style="margin:0;padding:0;background:#0c0a09;font-family:'Segoe UI',system-ui,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#0c0a09;padding:40px 16px;">
<tr><td align="center">
<table role="presentation" width="520" cellpadding="0" cellspacing="0" style="max-width:520px;">
<tr><td style="padding:0 8px 20px;">
<p style="margin:0;font-size:11px;letter-spacing:0.35em;text-transform:uppercase;color:#a8a29e;">{titulo}</p>
<div style="margin-top:8px;height:3px;width:48px;background:#f59e0b;border-radius:2px;"></div>
</td></tr>
<tr><td style="padding:12px 8px 32px;">
<div style="font-size:18px;line-height:1.65;font-weight:500;color:#fafaf9;">{mensaje}</div>
</td></tr>
<tr><td style="padding:0 8px 28px;">
<p style="margin:0;font-size:12px;color:#57534e;">{nombre}</p>
</td></tr>
<tr><td style="padding:0 8px 8px;border-top:1px solid #292524;">
<div style="padding-top:22px;font-size:12px;line-height:1.65;color:#a8a29e;">{pie_informativo}</div>
</td></tr>
</table></td></tr></table></body></html>"""

EMAIL_PLANTILLAS: dict[str, _EmailTpl] = {
    "basico": {
        "id": "basico",
        "label": "Básico — tarjeta con cabecera azul",
        "subject": "{titulo}",
        "body": "Hola {nombre},\n\n{mensaje}\n\n---\n\n{pie_informativo}",
        "html": _HTML_BASICO,
    },
    "formal": {
        "id": "formal",
        "label": "Formal — membrete serio (serif)",
        "subject": "{titulo}",
        "body": "Estimado/a {nombre}:\n\n{mensaje}\n\nCordial saludo.\n\n---\n\n{pie_informativo}",
        "html": _HTML_FORMAL,
    },
    "solo_contenido": {
        "id": "solo_contenido",
        "label": "Solo contenido — minimal oscuro",
        "subject": "{titulo}",
        "body": "{mensaje}\n\n---\n\n{pie_informativo}",
        "html": _HTML_SOLO,
    },
}

SMS_PLANTILLAS: dict[str, _SmsTpl] = {
    "demo_buen_dia": {
        "id": "demo_buen_dia",
        "label": "1 — Buen día + demostración prueba técnica",
        "text": (
            "Hola {nombre} buen día. Este mensaje hace parte de la demostración de mi prueba de "
            "desarrollo. Gracias por su atención."
        ),
    },
    "demo_sms_prueba": {
        "id": "demo_sms_prueba",
        "label": "2 — SMS prueba de desarrollo",
        "text": (
            "Hola {nombre} este SMS corresponde a una prueba de desarrollo que estoy realizando. "
            "¡Gracias por revisarlo!"
        ),
    },
    "demo_demostracion": {
        "id": "demo_demostracion",
        "label": "3 — Demostración prueba (corto)",
        "text": (
            "Hola {nombre} Este mensaje es parte de la demostración de mi prueba de desarrollo. "
            "¡Gracias!"
        ),
    },
}

DEFAULT_EMAIL = "basico"
DEFAULT_SMS = "demo_buen_dia"


def _ctx(nombre: str, titulo: str, mensaje: str) -> dict[str, str]:
    return {
        "nombre": (nombre or "").strip() or "cliente",
        "titulo": (titulo or "").strip() or "Aviso",
        "mensaje": (mensaje or "").strip(),
    }


def _ctx_html(nombre: str, titulo: str, mensaje: str) -> dict[str, str]:
    """Valores escapados para HTML (evita XSS si el usuario escribe &lt; etc.)."""
    c = _ctx(nombre, titulo, mensaje)
    msg = html_module.escape(c["mensaje"], quote=False)
    return {
        "nombre": html_module.escape(c["nombre"], quote=False),
        "titulo": html_module.escape(c["titulo"], quote=False),
        "mensaje": msg.replace("\n", "<br />\n"),
    }


def render_email(plantilla_id: str, nombre: str, titulo: str, mensaje: str) -> tuple[str, str, str]:
    tid = plantilla_id if plantilla_id in EMAIL_PLANTILLAS else DEFAULT_EMAIL
    t = EMAIL_PLANTILLAS[tid]
    c_plain = _ctx(nombre, titulo, mensaje)
    c_plain["pie_informativo"] = CORREO_PIE_PRUEBA_TECNICA
    subject = t["subject"].format(**c_plain)
    plain = t["body"].format(**c_plain)
    c_h = _ctx_html(nombre, titulo, mensaje)
    c_h["pie_informativo"] = _pie_html()
    html_out = t["html"].format(**c_h)
    return subject, plain, html_out


def render_sms(plantilla_id: str, nombre: str, titulo: str, mensaje: str) -> str:
    tid = plantilla_id if plantilla_id in SMS_PLANTILLAS else DEFAULT_SMS
    t = SMS_PLANTILLAS[tid]
    c = _ctx(nombre, titulo, mensaje)
    return t["text"].format(**c)[:1600]


def listar_plantillas() -> dict[str, list[dict[str, Any]]]:
    return {
        "email": [{"id": p["id"], "label": p["label"]} for p in EMAIL_PLANTILLAS.values()],
        "sms": [{"id": p["id"], "label": p["label"]} for p in SMS_PLANTILLAS.values()],
    }
