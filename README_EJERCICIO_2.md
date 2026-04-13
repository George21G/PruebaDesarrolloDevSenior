# Ejercicio 2 — Pipeline de transformación (siniestros)

[Volver al índice del repo](README.md)

**Código principal:** `ejercicio_2_pipeline.py`  
**API de demo:** `POST /api/ex2/pipeline`, `POST /api/ex2/pipeline/stream` en `server/main.py`.

---

## Relación con el PDF

El PDF hablaba de eventos con `event_type` y `ts`. Aquí el dominio es **reclamaciones / siniestros** (`idSiniestro`, fechas de aviso y ocurrencia, `codRamo`, etc.): es el **mismo diseño** (filtrar inválidos, normalizar tiempo a UTC, enriquecer, agregar en ventanas de 5 minutos) con otro vocabulario del negocio que se conoce en ajusta.

## Por qué generadores y no `list` en cada paso

Porque el enunciado imagina como un **stream**: puede ser grande o largo. Si cada paso materializa una lista nueva, duplicariamos memoria sin necesidad. Encadenamos iteradores y solo armamos listas grandes cuando el contrato HTTP obliga (por ejemplo un JSON con todos los `transformed_claims`). Para acercarnos a streaming real también expusimos **`POST /api/ex2/pipeline/stream`**: NDJSON línea a línea (`claim`, `window`, cierre `pipeline_errors`), y el navegador lee con `ReadableStream` sin tragarse el body entero como un solo JSON.

## Cómo escalaría con un stream infinito

Yo usaria los pasos; el agregador de 5 minutos asume **orden por tiempo** del instante que usamos (aviso, o si no hay, ocurrencia). Si el stream llega desordenado, en producción metería buffer o ventana de reordenación. Para infinito, flush de buckets por política de tiempo o tamaño, no acumular “todo el histórico” en RAM.

## JSON de ejemplo que dejamos precargado en la UI (y que sí ejecutamos)

Este es el bloque que viene en `web/src/App.tsx` como `SAMPLE_CLAIMS`; sirve para ver **tolerancia a fallos** y **limpieza**:

- **SIN-2025-A:** registro “gordo”, con strings vacíos que `strip_empty_fields_deep` quita y deja rutas en `meta.vacios_omitidos`.
- **SIN-2025-B:** más liviano; pasa el pipeline y entra en ventanas.
- **Tercer objeto:** sin `idSiniestro` → se descarta y se loguea error (no tumba al resto).
- **SIN-2025-C:** `fechaAvisoStro` inválida → error en log, ese registro no llega limpio al agregador como los demás.

```json
[
  {
    "idSiniestro": "SIN-2025-A",
    "nroStro": "1001",
    "codSucursal": 7,
    "codRamo": 12,
    "nroPol": "POL-998877",
    "fechaAvisoStro": "2025-02-28T15:20:00",
    "fechaOcurrenciaStro": "2025-02-28T15:25:00",
    "codCausaStro": 88,
    "nombreReporta": "Ana López",
    "existeInformeTransito": true,
    "detalleStro": "Ejemplo de relato",
    "codMunicipioStro": 76001,
    "direccionStro": "Carrera 1 # 2-3",
    "descripcionDaniosVehiculo": "",
    "descripcionDaniosVehiculoAfectado": "",
    "vehiculo": { "placa": "ABC123", "marca": "Genérica" }
  },
  {
    "idSiniestro": "SIN-2025-B",
    "codRamo": 12,
    "codMunicipioStro": 5001,
    "fechaAvisoStro": "2025-02-28T15:40:00"
  },
  { "nroStro": "999", "fechaAvisoStro": "2025-02-28T16:00:00" },
  {
    "idSiniestro": "SIN-2025-C",
    "codRamo": 5,
    "fechaAvisoStro": "fecha-mala"
  }
]
```

Pasos del pipeline en código: `filter_has_id_siniestro` → `strip_empty_fields_deep` → `normalize_fechas_siniestro_utc` → `enrich_siniestro_metadata` → agregación 5 min por `codRamo`. Lista declarativa + `functools.reduce` en `ejercicio_2_pipeline.py`.

## Tabla rápida

| Requisito PDF (adaptado) | Implementación |
|--------------------------|----------------|
| Filtrar sin campo clave | Sin `idSiniestro` → skip + log |
| Timestamps UTC | `normalize_fechas_siniestro_utc` |
| Metadata | `meta` con conteos, vacíos omitidos, etc. |
| Ventanas 5 min | `aggregate_5min_por_ramo` |
| Errores aislados | `logging` en `pipeline.errors` |
| Extra composición | `STEPS_PRE_AGGREGATE` + `reduce` |

## Cómo ejecutar solo este ejercicio

Desde Python puedes importar `run_pipeline_api`, `iter_pipeline_api_events`, etc. desde `ejercicio_2_pipeline.py` y pasar una lista de dicts. Con la demo: pestaña “Pipeline” en el front o `curl` a `POST /api/ex2/pipeline` con body `{ "claims": [ ... ] }`. Detalle de terminales en [README.md](README.md#cómo-ejecutar).

## En la sesión en vivo

Lleva localizados: `STEPS_PRE_AGGREGATE`, `iter_pipeline_api_events`, `filter_has_id_siniestro`. Caso real: el JSON `SIN-2025-*` de arriba y la diferencia entre respuesta JSON única y NDJSON stream.

```json extra (3 eventos en un mismo json)

[
  {
    "idSiniestro": "999003",
    "nroStro": "1003",
    "codSucursal": 12,
    "codRamo": 4,
    "nroPol": "POL789456",
    "fechaAvisoStro": "2025-02-28T15:20:00",
    "fechaOcurrenciaStro": "2025-02-28T15:25:00",
    "codCausaStro": 18,
    "nombreReporta": "Luis Martinez",
    "existeInformeTransito": true,
    "detalleStro": "Choque en intersección",
    "codMunicipioStro": 76001,
    "direccionStro": "CL 10 # 5-20",
    "descripcionDaniosVehiculo": "Rayones laterales",
    "descripcionDaniosVehiculoAfectado": "Daño en bumper",
    "vehiculo": {
      "placa": "DEF456",
      "marca": "Chevrolet",
      "claseVehiculo": "AUTOMOVIL",
      "modelo": 2019,
      "cilindraje": 1600,
      "color": "BLANCO",
      "tipoServicio": "Particular",
      "motor": "MTR456789",
      "chasis": "CHS987654321",
      "vin": "VIN987654321",
      "tipoCarroceria": "HATCHBACK",
      "tipoCombustible": "GASOLINA",
      "codFasecolda": "03"
    },
    "roles": [],
    "vehiculoAfectado": {
      "placa": "GHI789",
      "marca": "Kia",
      "claseVehiculo": "AUTOMOVIL",
      "modelo": 2018,
      "tieneTodoriesgo": false
    },
    "contacto": {
      "tipoContacto": "Email",
      "nombre": "Luis Martinez",
      "telefono": "3019876543",
      "correo": "luis@mail.com"
    },
    "coberturas": [{ "codCobertura": 10, "vlrReclamado": 300000 }]
  },
  {
    "idSiniestro": "999001",
    "nroStro": "1001",
    "codSucursal": 10,
    "codRamo": 5,
    "nroPol": "POL123456",
    "fechaAvisoStro": "2025-03-01T10:00:00",
    "fechaOcurrenciaStro": "2025-03-01T10:30:00",
    "codCausaStro": 20,
    "nombreReporta": "Carlos Gomez",
    "existeInformeTransito": true,
    "detalleStro": "Colisión en vía principal",
    "codMunicipioStro": 11001,
    "direccionStro": "CL 50 # 20-30",
    "descripcionDaniosVehiculo": "Daño en puerta izquierda",
    "descripcionDaniosVehiculoAfectado": "Golpe frontal",
    "vehiculo": {
      "placa": "ABC123",
      "marca": "Toyota",
      "claseVehiculo": "AUTOMOVIL",
      "modelo": 2022,
      "cilindraje": 2000,
      "color": "NEGRO",
      "tipoServicio": "Particular",
      "motor": "XYZ123456",
      "chasis": "CHS123456789",
      "vin": "VIN123456789",
      "tipoCarroceria": "SEDAN",
      "tipoCombustible": "GASOLINA",
      "codFasecolda": "02"
    },
    "roles": [
      {
        "rol": "Propietario",
        "nombre": "Carlos",
        "primerApellido": "Gomez",
        "segundoApellido": "Lopez",
        "codTipoDocumento": "CC",
        "numDocumento": "123456789",
        "codLugarExpedicion": 11001,
        "fechaExpedicion": "2010-05-10",
        "contactoDirecciones": [
          { "direccion": "Cra 10 # 20-30", "codMunicipio": 11001, "esPrincipal": true }
        ],
        "contactoEmails": [{ "email": "carlos@mail.com", "esPrincipal": true }],
        "contactoTelefonos": [{ "telefono": "3001234567", "esPrincipal": true }]
      }
    ],
    "vehiculoAfectado": {
      "placa": "XYZ789",
      "marca": "Mazda",
      "claseVehiculo": "AUTOMOVIL",
      "modelo": 2021,
      "tieneTodoriesgo": true
    },
    "contacto": {
      "tipoContacto": "Celular",
      "nombre": "Carlos Gomez",
      "telefono": "3001234567",
      "correo": "carlos@mail.com"
    },
    "coberturas": [{ "codCobertura": 15, "vlrReclamado": 800000 }]
  },
  {
    "idSiniestro": "999004",
    "nroStro": "",
    "codSucursal": 8,
    "codRamo": 0,
    "nroPol": "POL456123",
    "fechaAvisoStro": "2025-04-10T09:15:00",
    "fechaOcurrenciaStro": "",
    "codCausaStro": 0,
    "nombreReporta": "Ana Torres",
    "existeInformeTransito": false,
    "detalleStro": "Accidente leve en parqueadero",
    "codMunicipioStro": 11001,
    "direccionStro": "",
    "descripcionDaniosVehiculo": "Rasguño en la puerta",
    "descripcionDaniosVehiculoAfectado": "",
    "vehiculo": {
      "placa": "JKL321",
      "marca": "Renault",
      "claseVehiculo": "AUTOMOVIL",
      "modelo": 2018,
      "cilindraje": 1600,
      "color": "",
      "tipoServicio": "Particular",
      "motor": "",
      "chasis": "CHS123987456",
      "vin": "",
      "tipoCarroceria": "",
      "tipoCombustible": "GASOLINA",
      "codFasecolda": ""
    },
    "roles": [
      {
        "rol": "Propietario",
        "nombre": "Ana",
        "primerApellido": "Torres",
        "segundoApellido": "",
        "codTipoDocumento": "CC",
        "numDocumento": "987654321",
        "codLugarExpedicion": 11001,
        "fechaExpedicion": "",
        "contactoDirecciones": [
          { "direccion": "", "codMunicipio": 11001, "esPrincipal": true }
        ],
        "contactoEmails": [{ "email": "ana@mail.com", "esPrincipal": true }],
        "contactoTelefonos": [{ "telefono": "", "esPrincipal": true }]
      }
    ],
    "vehiculoAfectado": {
      "placa": "",
      "marca": "Mazda",
      "claseVehiculo": "",
      "modelo": 0,
      "tieneTodoriesgo": false
    },
    "contacto": {
      "tipoContacto": "",
      "nombre": "Ana Torres",
      "telefono": "3000000000",
      "correo": ""
    },
    "coberturas": [{ "codCobertura": 12, "vlrReclamado": 0 }]
  },
  {
    "idSiniestro": "",
    "nroStro": "",
    "codSucursal": 0,
    "codRamo": 0,
    "nroPol": "",
    "fechaAvisoStro": "",
    "fechaOcurrenciaStro": "",
    "codCausaStro": 0,
    "nombreReporta": "",
    "existeInformeTransito": false,
    "detalleStro": "",
    "codMunicipioStro": 0,
    "direccionStro": "",
    "descripcionDaniosVehiculo": "",
    "descripcionDaniosVehiculoAfectado": "",
    "vehiculo": {
      "placa": "",
      "marca": "",
      "claseVehiculo": "",
      "modelo": 0,
      "cilindraje": 0,
      "color": "",
      "tipoServicio": "",
      "motor": "",
      "chasis": "",
      "vin": "",
      "tipoCarroceria": "",
      "tipoCombustible": "",
      "codFasecolda": ""
    },
    "roles": [],
    "vehiculoAfectado": {
      "placa": "",
      "marca": "",
      "claseVehiculo": "",
      "modelo": 0,
      "tieneTodoriesgo": false
    },
    "contacto": { "tipoContacto": "", "nombre": "", "telefono": "", "correo": "" },
    "coberturas": []
  }
]