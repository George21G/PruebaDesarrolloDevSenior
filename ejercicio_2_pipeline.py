from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator
from datetime import datetime, timedelta, timezone
from functools import reduce
from typing import Any, Literal

errlog = logging.getLogger("pipeline.errors")

WINDOW = timedelta(minutes=5)
_CAMPOS_FECHA = ("fechaAvisoStro", "fechaOcurrenciaStro")


def _parse_fecha_a_utc(val: Any) -> datetime | None:
    if isinstance(val, datetime):
        dt = val
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    try:
        s = str(val).strip()
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def filter_has_id_siniestro(source: Iterable[dict]) -> Iterator[dict]:
    for row in source:
        if row.get("idSiniestro") not in (None, ""):
            yield row
        else:
            errlog.error("sin idSiniestro: %s", row)


_OMITIDO = object()


def _deep_strip_empty(value: Any, path: str, rutas_omitidas: list[str]) -> Any:
    if value is None or value == "":
        if path:
            rutas_omitidas.append(path)
        return _OMITIDO
    if isinstance(value, dict):
        out: dict[str, Any] = {}
        for k, v in value.items():
            p = f"{path}.{k}" if path else k
            nv = _deep_strip_empty(v, p, rutas_omitidas)
            if nv is _OMITIDO:
                continue
            out[k] = nv
        if not out:
            return _OMITIDO
        return out
    if isinstance(value, list):
        out_list: list[Any] = []
        for i, item in enumerate(value):
            p = f"{path}[{i}]"
            nv = _deep_strip_empty(item, p, rutas_omitidas)
            if nv is _OMITIDO:
                continue
            out_list.append(nv)
        if not out_list:
            return _OMITIDO
        return out_list
    return value


def strip_empty_fields_deep(source: Iterable[dict]) -> Iterator[dict]:
    for row in source:
        rutas: list[str] = []
        sid = row.get("idSiniestro", "?")
        cleaned = _deep_strip_empty(dict(row), "", rutas)
        if cleaned is _OMITIDO or not isinstance(cleaned, dict):
            errlog.error("registro sin datos útiles tras limpieza profunda: idSiniestro=%s", sid)
            continue
        cleaned["_vacios_omitidos"] = rutas
        yield cleaned


def normalize_fechas_siniestro_utc(source: Iterable[dict]) -> Iterator[dict]:
    for row in source:
        out = dict(row)
        parsed: dict[str, datetime] = {}
        tenia_alguna_clave_fecha = any(k in out for k in _CAMPOS_FECHA)
        for key in _CAMPOS_FECHA:
            if key not in out:
                continue
            dt = _parse_fecha_a_utc(out[key])
            if dt is None:
                errlog.error(
                    "fecha inválida %s en idSiniestro=%s: %r",
                    key,
                    out.get("idSiniestro"),
                    out[key],
                )
                del out[key]
                continue
            out[key] = dt
            parsed[key] = dt

        inst = parsed.get("fechaAvisoStro") or parsed.get("fechaOcurrenciaStro")
        if inst is None:
            if not tenia_alguna_clave_fecha:
                errlog.error(
                    "sin fechaAviso ni fechaOcurrencia en registro: idSiniestro=%s",
                    out.get("idSiniestro"),
                )
            continue
        out["_instante_utc"] = inst
        yield out


def enrich_siniestro_metadata(source: Iterable[dict]) -> Iterator[dict]:
    for row in source:
        out = dict(row)
        vacios = out.pop("_vacios_omitidos", [])
        roles = out.get("roles")
        if not isinstance(roles, list):
            roles = []
        cob = out.get("coberturas")
        if not isinstance(cob, list):
            cob = []
        meta: dict[str, Any] = {
            "procesado": True,
            "numRoles": len(roles),
            "numCoberturas": len(cob),
            "tieneVehiculo": bool(out.get("vehiculo")),
            "tieneVehiculoAfectado": bool(out.get("vehiculoAfectado")),
            "vacios_omitidos": vacios,
        }
        if "existeInformeTransito" in out:
            meta["existeInformeTransito"] = out["existeInformeTransito"]
        for k in ("codMunicipioStro", "codCausaStro", "codSucursal"):
            if k in out and out[k] not in (None, ""):
                meta[k] = out[k]
        yield {**out, "meta": meta}


STEPS_PRE_AGGREGATE: list[Callable[[Iterable], Iterator]] = [
    filter_has_id_siniestro,
    strip_empty_fields_deep,
    normalize_fechas_siniestro_utc,
    enrich_siniestro_metadata,
]


def iter_transformed_claims(claims: Iterable[dict]) -> Iterator[dict]:
    return reduce(lambda acc, step: step(acc), STEPS_PRE_AGGREGATE, claims)


def claim_to_json_value(obj: Any) -> Any:
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {k: claim_to_json_value(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [claim_to_json_value(v) for v in obj]
    return obj


class _FiveMinuteRamoAggregator:
    __slots__ = ("_bucket", "_current")

    def __init__(self) -> None:
        self._bucket: dict[datetime, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self._current: datetime | None = None

    def _flush_upto(self, upto: datetime) -> Iterator[dict]:
        keys = sorted(k for k in self._bucket if k < upto)
        for k in keys:
            counts = dict(self._bucket.pop(k))
            yield {"window_start": k.isoformat(), "counts": counts}
        self._current = upto

    def process_row(self, row: dict) -> Iterator[dict]:
        ts: datetime = row["_instante_utc"]
        start = ts - timedelta(
            minutes=ts.minute % 5,
            seconds=ts.second,
            microseconds=ts.microsecond,
        )
        if self._current is None:
            self._current = start
        elif start > self._current:
            yield from self._flush_upto(start)
        ramo = str(row.get("codRamo", "sin_ramo"))
        b = self._bucket[start]
        b[ramo] = b.get(ramo, 0) + 1

    def finalize(self) -> Iterator[dict]:
        if self._bucket and self._current is not None:
            end = max(self._bucket) + WINDOW
            yield from self._flush_upto(end)


def aggregate_5min_por_ramo(source: Iterable[dict]) -> Iterator[dict]:
    agg = _FiveMinuteRamoAggregator()
    for row in source:
        yield from agg.process_row(row)
    yield from agg.finalize()


def iter_pipeline_api_events(
    claims: Iterable[dict],
) -> Iterator[tuple[Literal["claim", "window"], dict[str, Any]]]:
    agg = _FiveMinuteRamoAggregator()
    for row in iter_transformed_claims(claims):
        yield from (("window", w) for w in agg.process_row(row))
        yield ("claim", claim_to_json_value(dict(row)))
    yield from (("window", w) for w in agg.finalize())


def run_pipeline(
    claims: Iterable[dict],
    steps: list[Callable[[Iterable], Iterator]] | None = None,
) -> Iterator[dict]:
    if steps is not None:
        return reduce(lambda acc, step: step(acc), steps, claims)
    return aggregate_5min_por_ramo(iter_transformed_claims(claims))


def run_pipeline_api(
    claims: Iterable[dict],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    transformed_claims: list[dict[str, Any]] = []
    windows: list[dict[str, Any]] = []
    for kind, payload in iter_pipeline_api_events(claims):
        if kind == "claim":
            transformed_claims.append(payload)
        else:
            windows.append(payload)
    return transformed_claims, windows