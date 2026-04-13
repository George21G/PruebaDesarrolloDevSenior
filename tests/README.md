# Pruebas unitarias

## Python (pytest)

Desde la **raíz del repositorio**:

```bash
pip install -r requirements-dev.txt
python -m pytest tests -v
```

Qué cubre:

| Archivo | Ámbito |
|---------|--------|
| `test_ejercicio_1_notificaciones.py` | Filtros (`ChannelMustBeOn`, `QuietHours` con hora mockeada), `NotificationService` (error en un canal no corta el resto). |
| `test_ejercicio_2_pipeline.py` | Pasos del pipeline (`filter`, `strip`, `normalize`, `enrich`, agregación 5 min, `run_pipeline_api`). |
| `test_server_db.py` | `normalize_colombia_mobile_e164` (demo SMS), sin levantar FastAPI. |

`conftest.py` añade la raíz del repo a `sys.path` para importar `ejercicio_1_notificaciones` y `ejercicio_2_pipeline`.

## JavaScript — ejercicio 3

El módulo `ejercicio_3_ttl_cache.mjs` tiene pruebas en la raíz del repo:

```bash
node ejercicio_3_ttl_cache.test.mjs
node ejercicio_3_casos/run_all.mjs
```

Casos narrados y modo verbose: ver `ejercicio_3_casos/run_one.mjs` (`-v`).

## API FastAPI

No hay batería automática de integración HTTP en esta carpeta; la demo se prueba manualmente con el front o con `curl`/`httpx` si más adelante quieres añadir `tests/test_api_ex1.py` con `TestClient`.
