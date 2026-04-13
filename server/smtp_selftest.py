"""Prueba SMTP con el mismo orden de .env que main.py. No imprime la contraseña."""
from __future__ import annotations

import os
import smtplib
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SERVER_DIR = Path(__file__).resolve().parent


def load_env_like_main() -> None:
    enc = "utf-8-sig"
    paths = [
        ROOT / ".env",
        SERVER_DIR / ".env",
        Path.cwd() / ".env",
        Path.cwd() / "server" / ".env",
    ]
    for p in paths:
        if p.is_file():
            load_dotenv(p, encoding=enc, override=True)
            print(f"cargado (override): {p}")


def main() -> int:
    load_env_like_main()
    host = (os.environ.get("SMTP_HOST") or "").strip()
    port = int((os.environ.get("SMTP_PORT") or "587").strip())
    user = (os.environ.get("SMTP_USER") or "").strip()
    password = (os.environ.get("SMTP_PASSWORD") or "").strip()
    mail_from = (os.environ.get("SMTP_FROM") or "").strip() or user
    ssl_flag = (os.environ.get("SMTP_SSL") or "").lower() in ("1", "true", "yes")
    use_ssl = ssl_flag or port == 465

    print(
        f"SMTP_HOST={host!r} SMTP_PORT={port} SMTP_USER={user!r} "
        f"SMTP_FROM={mail_from!r} password_chars={len(password)} "
        f"SMTP_SSL/env_implicit_ssl={use_ssl}"
    )

    if not host or not user or not password:
        print("ERROR: faltan SMTP_HOST, SMTP_USER o SMTP_PASSWORD tras cargar .env")
        return 1

    def attempt(label: str, ssl: bool, p: int) -> None:
        if ssl:
            with smtplib.SMTP_SSL(host, p, timeout=30) as smtp:
                smtp.login(user, password)
        else:
            with smtplib.SMTP(host, p, timeout=30) as smtp:
                smtp.starttls()
                smtp.login(user, password)
        print(f"OK {label}")

    try:
        if use_ssl:
            attempt(f"SMTP_SSL puerto {port}", True, port)
        else:
            attempt(f"STARTTLS puerto {port}", False, port)
    except smtplib.SMTPAuthenticationError as e:
        print(f"FALLO autenticación (535 suele ser Gmail): {e}")
        if port == 587:
            print("Probando SMTP_SSL puerto 465 por si 587 falla en tu red...")
            try:
                attempt("SMTP_SSL puerto 465", True, 465)
                return 0
            except Exception as e2:
                print(f"También falló 465: {e2!r}")
        return 1
    except Exception as e:
        print(f"FALLO: {e!r}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
