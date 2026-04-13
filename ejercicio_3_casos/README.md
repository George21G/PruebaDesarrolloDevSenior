# Carpeta `ejercicio_3_casos` — guía de pruebas manuales

Pruebas **por script** sobre `TTLCache` (`../ejercicio_3_ttl_cache.mjs`): 5 casos **verdes** (deben pasar) y 5 **rojos** (aserciones incorrectas a propósito; el runner las trata como fallo esperado).

**Ejecución** (desde la raíz del repo):

```bash
node ejercicio_3_casos/run_all.mjs
node ejercicio_3_casos/run_one.mjs 3
node ejercicio_3_casos/run_one.mjs -v 2
```

---

## 1. `verbose_log.mjs` — trazas en modo verbose

**Para qué sirve (una frase):** Imprime líneas `│ …` en consola solo cuando `run_one.mjs` activa `EJ3_VERBOSE=1` (`-v` / `--verbose`).

| Línea | Qué hace |
|------|-----------|
| 1 | Comentario: cuándo se activa el log. |
| 3 | Declara `step(msg, detalle)` exportada. |
| 4 | Si la variable de entorno no es `'1'`, no imprime nada (silencio en `run_all` y sin `-v`). |
| 5–6 | Si hay segundo argumento, loguea mensaje + detalle (objeto, número, etc.). |
| 7–8 | Si no hay detalle, solo el mensaje con prefijo `│`. |
| 10 | Fin del archivo. |

---

## 2. `run_all.mjs` — los 10 casos seguidos

**Para qué sirve (una frase):** Importa los 10 módulos, ejecuta `run()` de cada uno y clasifica el resultado según `debeFallar`; al final resume y pone `exitCode 1` solo si un verde falló o un rojo pasó por error.

| Línea | Qué hace |
|------|-----------|
| 1–6 | Comentario de cabecera + cómo invocar desde la raíz. |
| 7–16 | Import estático de cada `caso_XX_….mjs` como namespace `c01`…`c10`. |
| 18 | Arreglo ordenado de esos módulos. |
| 20–23 | Contadores: verdes OK/mal, rojos esperado / inesperado. |
| 25 | Bucle por cada módulo del pipeline de pruebas. |
| 26–27 | Lee `debeFallar` y `titulo` exportados por el caso. |
| 28–36 | `try`: ejecuta `run()`. Si era rojo y no lanzó → error lógico. Si era verde y pasó → log OK y suma. |
| 37–45 | `catch`: si era rojo → fallo esperado; si era verde → FAIL y muestra error. |
| 46 | Cierra el `for`. |
| 49–51 | Imprime resumen 5+5. |
| 53–55 | Código de salida 1 si la batería no cuadra con el diseño. |

---

## 3. `run_one.mjs` — un solo caso + opción `-v`

**Para qué sirve (una frase):** Resuelve el argumento (número 1–10 o nombre de archivo), importa **dinámicamente** ese módulo, opcionalmente imprime cabecera y trazas `step`, y aplica la misma lógica verde/rojo que `run_all` pero para un archivo.

| Línea | Qué hace |
|------|-----------|
| 1–9 | Comentario de uso, ejemplos con `-v` / `--verbose`. |
| 10–11 | Import de `path` y utilidades `fileURLToPath` / `pathToFileURL` para ESM y rutas absolutas. |
| 13 | `__dirname` de **esta** carpeta (necesario en `.mjs` sin CommonJS). |
| 15–26 | Lista fija `FILES` en orden 01…10. |
| 28–39 | `resolveArg`: convierte `"3"` → tercer archivo; nombre exacto; o substring que matchee un único archivo. |
| 41–44 | Parsea `argv`: detecta `-v` / `--verbose`, pone `process.env.EJ3_VERBOSE = '1'`, quita flags del resto de argumentos. |
| 46 | Resuelve primer argumento posicional al nombre de archivo. |
| 47–57 | Si no hay argumento válido → mensaje de ayuda + `exitCode 1`. |
| 58 | `else`: rama de ejecución normal. |
| 59 | `import()` dinámico del `.mjs` elegido (URL file://). |
| 60–61 | Lee `debeFallar` y `titulo`. |
| 63–70 | Si verbose: imprime marco ASCII con archivo, título y tipo verde/rojo. |
| 72–80 | `try` / `run()`: rojo que pasa → ERROR; verde que pasa → OK + pie verbose. |
| 81–95 | `catch`: rojo → FAIL esperado + primera línea del error si verbose; verde → FAIL + stack. |
| 97 | Línea en blanco extra si verbose. |
| 98 | Fin del `else`. |

---

## 4. Tabla de casos (una frase cada uno)

| # | Archivo | `debeFallar` | Qué prueba (frase corta) |
|---|---------|--------------|---------------------------|
| 01 | `caso_01_get_sin_clave.mjs` | `false` | `get` de clave inexistente devuelve `null`. |
| 02 | `caso_02_set_y_get.mjs` | `false` | `set` + `get` devuelven el mismo valor guardado. |
| 03 | `caso_03_delete.mjs` | `false` | Tras `delete`, `get` vuelve a `null`. |
| 04 | `caso_04_get_expirado.mjs` | `false` | TTL corto + espera; `get` expirado es `null` dos veces (lazy). |
| 05 | `caso_05_set_sobrescribe.mjs` | `false` | Dos `set` misma clave; queda el último valor. |
| 06 | `caso_06_eviccion_expira_antes.mjs` | `true` | Aserción tipo LRU; la implementación correcta expulsa por **expiración antes**, no por orden. |
| 07 | `caso_07_maxsize_uno.mjs` | `true` | Exige dos claves vivas con `maxSize: 1` (imposible si la cache respeta capacidad). |
| 08 | `caso_08_get_or_fetch_hit.mjs` | `true` | Exige dos ejecuciones de `fetchFn`; la implementación correcta hace **hit** en el segundo. |
| 09 | `caso_09_thundering_herd.mjs` | `true` | Exige 5 fetches concurrentes; la correcta **deduplica** a 1. |
| 10 | `caso_10_constructor_invalido.mjs` | `true` | Exige `TypeError`; la implementación correcta usa `RangeError` para `maxSize` inválido. |

---

## 5. Cada `caso_XX` — patrón común

Casi todos siguen el mismo esqueleto:

1. **Imports:** `assert/strict`, `TTLCache`, `step` (verbose).
2. **Exports:** `titulo` (texto humano), `debeFallar` (`true`/`false`).
3. **`run()`:** async (aunque muchos no usan `await` salvo timeouts); llamadas a `step('…')` y `assert…`.

### `caso_01_get_sin_clave.mjs` (líneas 1–16)

| Línea | Qué hace |
|------|-----------|
| 1–3 | Imports. |
| 5–6 | Metadatos del caso. |
| 8 | Inicio `run()`. |
| 9–10 | Trazas + instancia cache `maxSize: 10`. |
| 11–12 | Trazas + `get` de clave que no existe. |
| 13–14 | Trazas + `assert.equal(v, null)`. |
| 15–16 | Trazas fin + cierre. |

### `caso_02_set_y_get.mjs` (1–18)

| Línea | Qué hace |
|------|-----------|
| 9–12 | Crea cache, `set` objeto con TTL 60s. |
| 13–16 | `get`, traza valor, `deepEqual` con `{ name: 'Ana' }`. |

### `caso_03_delete.mjs` (1–18)

| Línea | Qué hace |
|------|-----------|
| 11–14 | `set`, `delete`, `get` debe ser `null`. |

### `caso_04_get_expirado.mjs` (1–20)

| Línea | Qué hace |
|------|-----------|
| 11–12 | `set` con TTL 5 ms. |
| 13–14 | `await` 20 ms para vencer TTL. |
| 15–18 | Dos `get` consecutivos: ambos `null` (entrada eliminada en el primero). |

### `caso_05_set_sobrescribe.mjs` (1–18)

| Línea | Qué hace |
|------|-----------|
| 11–14 | `set('k',1)` luego `set('k',2)`. |
| 15–16 | `get('k') === 2`. |

### `caso_06_eviccion_expira_antes.mjs` (1–22)

| Línea | Qué hace |
|------|-----------|
| 10–11 | Cache `maxSize: 2`. |
| 12–17 | `a` largo TTL, `b` corto, `c` largo → tercer `set` fuerza evicción. |
| 18–21 | **Rojo:** espera `b` aún presente; implementación buena deja `b` fuera. |

### `caso_07_maxsize_uno.mjs` (1–18)

| Línea | Qué hace |
|------|-----------|
| 10–14 | `maxSize: 1`, `set a` luego `set b`. |
| 15–17 | **Rojo:** pide ambos valores; solo puede quedar uno. |

### `caso_08_get_or_fetch_hit.mjs` (1–24)

| Línea | Qué hace |
|------|-----------|
| 10–16 | Contador `n`, `fetchFn` async incrementa `n`. |
| 17–21 | Dos `getOrFetch` misma clave; correcto `n===1`. |
| 22–23 | **Rojo:** `assert n===2`. |

### `caso_09_thundering_herd.mjs` (1–30)

| Línea | Qué hace |
|------|-----------|
| 10–17 | `slow` incrementa `n` y espera 25 ms. |
| 18–25 | `Promise.all` de 5× `getOrFetch('w', …)`. |
| 26–27 | Todos devuelven `7`. |
| 28–29 | **Rojo:** `n===5`; correcto `n===1`. |

### `caso_10_constructor_invalido.mjs` (1–13)

| Línea | Qué hace |
|------|-----------|
| 9–11 | Trazas explicando conflicto TypeError vs RangeError. |
| 12 | **Rojo:** `assert.throws(..., TypeError)`; correcto lanza `RangeError`. |

---

## 6. Coherencia `step` ↔ `run_one`

- `run_all.mjs` **no** define `EJ3_VERBOSE`; por eso las llamadas a `step()` no imprimen nada (comportamiento silencioso salvo OK/FAIL del runner).
- `run_one.mjs -v` pone `EJ3_VERBOSE=1` **antes** del `import()` del caso, así `verbose_log.mjs` ya ve la variable cuando se ejecutan los `step()` dentro de `run()`.

---

[Volver al README del ejercicio 3](../README_EJERCICIO_3.md)
