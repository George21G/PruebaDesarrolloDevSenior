"""Consultar o modificar app.db sin instalar sqlite3.exe (usa Python).

Desde la carpeta server/:

  python db_query.py
  python db_query.py "SELECT * FROM clientes;"
  python db_query.py "INSERT INTO clientes (nombre, email) VALUES ('Ana', 'a@test.com');"
"""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path


def main() -> None:
    db = Path(__file__).resolve().parent / "app.db"
    if not db.exists():
        print("No existe app.db. Arranca la API una vez para crearla.", file=sys.stderr)
        sys.exit(1)
    sql = (
        sys.argv[1]
        if len(sys.argv) > 1
        else "SELECT name FROM sqlite_master WHERE type='table' ORDER BY 1;"
    )
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql)
        rows = cur.fetchall()
        for r in rows:
            print(dict(r))
        if sql.lstrip().lower().startswith(("insert", "update", "delete", "create", "drop")):
            conn.commit()
            print(f"OK ({cur.rowcount} filas afectadas si aplica)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
