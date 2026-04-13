# Prueba técnica — desarrollador senior

Entrega en **Python** (ejercicios 1 y 2) y **JavaScript** (ejercicio 3). El PDF pedía **un README por ejercicio**; aquí están separados:

| Ejercicio | Documento |
|-----------|-----------|
| 1 · Notificaciones (OOP, filtros, quiet hours) | [README_EJERCICIO_1.md](README_EJERCICIO_1.md) |
| 2 · Pipeline de siniestros (generadores, ventanas 5 min) | [README_EJERCICIO_2.md](README_EJERCICIO_2.md) |
| 3 · TTLCache (async, concurrencia, heap) | [README_EJERCICIO_3.md](README_EJERCICIO_3.md) |

**Archivos núcleo:** `ejercicio_1_notificaciones.py`, `ejercicio_2_pipeline.py`, `ejercicio_3_ttl_cache.mjs`.

**Demo opcional (no venía en el PDF):** `server/` (FastAPI) + `web/` (Vite + React). Ahí probamos correo, SMS (Twilio) y el pipeline con JSON. El ejercicio 3 (`TTLCache`) se prueba con Node en el repo, no en la demo web. La API crea `server/app.db` (SQLite) con tablas `clientes` y `registros` para el tema de envío de correos y SMS.

---

## Cómo ejecutar

### Ejercicio 1 (solo script de demostración)

```bash
python ejercicio_1_notificaciones.py
```

### Ejercicio 2 (importar desde Python o usar la API)

Importa `run_pipeline_api`, `iter_pipeline_api_events`, etc. desde `ejercicio_2_pipeline.py`, o usa la demo abajo.

### Ejercicio 3

```bash
node ejercicio_3_ttl_cache.test.mjs
node ejercicio_3_casos/run_all.mjs
```

### Demo con interfaz (dos terminales)

**Terminal A — API** (carpeta `server/`):

```bash
pip install -r requirements.txt
python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
```

En Windows, si `uvicorn` no existe como comando, usa `python -m uvicorn`.

**Terminal B — front** (carpeta `web/`):

```bash
npm install
npm run dev
```

Abre `http://127.0.0.1:5173`. Si el API está en otro host, define `VITE_API_URL` en `.env` del front.

**Correo y SMS reales:** copia `server/.env.example` a `server/.env`. [Contraseña de aplicación Gmail](https://support.google.com/accounts/answer/185833). Twilio trial: a menudo solo números verificados en la consola.

### Pruebas unitarias

- **Python:** `pip install -r requirements-dev.txt` y luego `python -m pytest tests -v` (carpeta [`tests/`](tests/), detalle en [`tests/README.md`](tests/README.md)).
- **Ej. 3 (Node):** `node ejercicio_3_ttl_cache.test.mjs` y `node ejercicio_3_casos/run_all.mjs`.

---

## Sesión en vivo (Fase 2)

No se evalúa solo el resultado final: importa **explicar** lo entregado. Anclajes útiles:

- **Ej. 1:** `NotificationService.notify`, `QuietHoursFilter._quiet_now`, `ChannelMustBeOnFilter` → [README_EJERCICIO_1.md](README_EJERCICIO_1.md)
- **Ej. 2:** `STEPS_PRE_AGGREGATE`, `iter_pipeline_api_events`, `filter_has_id_siniestro` → [README_EJERCICIO_2.md](README_EJERCICIO_2.md)
- **Ej. 3:** `getOrFetch`, `_inFlight`, heap / evicción → [README_EJERCICIO_3.md](README_EJERCICIO_3.md)

Ejemplos concretos que ya probamos: SMS **Delivered** en Twilio, JSON `SIN-2025-*` en el pipeline, `run_one.mjs -v` en el cache (cada README lo desarrolla).
