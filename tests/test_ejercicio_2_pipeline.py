"""Pruebas unitarias — ejercicio 2 (pipeline de siniestros)."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

import pytest

from ejercicio_2_pipeline import (
    aggregate_5min_por_ramo,
    enrich_siniestro_metadata,
    filter_has_id_siniestro,
    iter_transformed_claims,
    normalize_fechas_siniestro_utc,
    run_pipeline_api,
    strip_empty_fields_deep,
)


def test_filter_has_id_siniestro_skips_empty_id(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.ERROR, logger="pipeline.errors")
    rows = [{"idSiniestro": "A"}, {"idSiniestro": ""}, {"nada": 1}]
    out = list(filter_has_id_siniestro(rows))
    assert len(out) == 1
    assert out[0]["idSiniestro"] == "A"
    assert "sin idSiniestro" in caplog.text


def test_strip_empty_removes_nested_empty_and_tracks_paths() -> None:
    src = [
        {
            "idSiniestro": "X",
            "foo": "",
            "nested": {"a": None, "b": 1},
        }
    ]
    out = list(strip_empty_fields_deep(src))
    assert len(out) == 1
    row = out[0]
    assert "foo" not in row
    assert row["nested"] == {"b": 1}
    paths = row["_vacios_omitidos"]
    assert "foo" in paths
    assert "nested.a" in paths


def test_normalize_sets_instante_from_aviso() -> None:
    src = [
        {
            "idSiniestro": "S1",
            "fechaAvisoStro": "2025-02-28T15:20:00",
            "codRamo": 12,
        }
    ]
    stripped = list(strip_empty_fields_deep(src))
    norm = list(normalize_fechas_siniestro_utc(stripped))
    assert len(norm) == 1
    assert "_instante_utc" in norm[0]
    assert norm[0]["codRamo"] == 12


def test_normalize_drops_row_with_invalid_date(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.ERROR, logger="pipeline.errors")
    src = [{"idSiniestro": "BAD", "fechaAvisoStro": "no-es-fecha"}]
    pipe = normalize_fechas_siniestro_utc(strip_empty_fields_deep(src))
    assert list(pipe) == []
    assert "inválida" in caplog.text or "fecha" in caplog.text.lower()


def test_enrich_adds_meta() -> None:
    row = {
        "idSiniestro": "E1",
        "fechaAvisoStro": "2025-01-01T12:00:00Z",
        "_vacios_omitidos": [],
    }
    norm = list(normalize_fechas_siniestro_utc([row]))
    enriched = list(enrich_siniestro_metadata(norm))
    assert len(enriched) == 1
    assert enriched[0]["meta"]["procesado"] is True
    assert "numRoles" in enriched[0]["meta"]


def test_aggregate_5min_counts_by_cod_ramo() -> None:
    rows = [
        {
            "idSiniestro": "a",
            "codRamo": 10,
            "_instante_utc": datetime(2025, 1, 1, 14, 7, 0, tzinfo=timezone.utc),
        },
        {
            "idSiniestro": "b",
            "codRamo": 10,
            "_instante_utc": datetime(2025, 1, 1, 14, 9, 0, tzinfo=timezone.utc),
        },
    ]
    windows = list(aggregate_5min_por_ramo(rows))
    assert windows
    last = windows[-1]
    assert "counts" in last
    assert last["counts"].get("10") == 2


def test_run_pipeline_api_returns_claims_and_windows() -> None:
    claims = [
        {
            "idSiniestro": "P1",
            "codRamo": 5,
            "fechaAvisoStro": "2025-06-01T10:00:00Z",
        }
    ]
    transformed, windows = run_pipeline_api(claims)
    assert len(transformed) >= 1
    assert any(c.get("meta", {}).get("procesado") for c in transformed)
    assert isinstance(windows, list)


def test_iter_transformed_full_chain() -> None:
    claims = [
        {
            "idSiniestro": "C1",
            "codRamo": 1,
            "fechaAvisoStro": "2025-03-01T08:00:00",
            "campoVacio": "",
        }
    ]
    out = list(iter_transformed_claims(claims))
    assert len(out) == 1
    assert out[0]["meta"]["vacios_omitidos"]
