# Ejercicio 3 — TTLCache (JavaScript)

[Volver al índice del repo](README.md)

**Código principal:** `ejercicio_3_ttl_cache.mjs`  
**Pruebas:** `ejercicio_3_ttl_cache.test.mjs`, carpeta `ejercicio_3_casos/` (`run_all.mjs`, `run_one.mjs`).  
**Demo:** pestaña del ejercicio 3 en `web/` (importa el mismo módulo).

---

## Qué estructura usamos para el orden de expiración

Un **min-heap** por `expiresAt` (junto con la clave), más un `Map` para acceso O(1) por `key`. La expiración es en gran parte **lazy** al hacer `get`; al expulsar por capacidad sacamos la entrada válida que **expira antes**, que es lo que pedía el enunciado (no LRU por orden de llegada).

## Qué pasa si dos llamadas simultáneas hacen `getOrFetch` con la misma clave

Guardamos la misma **Promise** en un `Map` `_inFlight`. El segundo caller espera la promesa del primero: **`fetchFn` se ejecuta una sola vez** (thundering herd / single-flight).

## Cómo lo probamos en la práctica

1. **Batería compacta** (desde la raíz del repo):

   ```bash
   node ejercicio_3_ttl_cache.test.mjs
   ```

   Ahí van get/set/delete, expiración con `setTimeout`, evicción por TTL más corto, `getOrFetch` con concurrencia y el constructor rechazando `maxSize < 1`.

2. **Casos narrados** en `ejercicio_3_casos/`:

   - Todos: `node ejercicio_3_casos/run_all.mjs` (5 casos verdes + 5 casos rojos intencionales).
   - Uno solo: `node ejercicio_3_casos/run_one.mjs 4` o con nombre de archivo, por ejemplo `caso_01_get_sin_clave.mjs`.
   - Flujo paso a paso en consola: `node ejercicio_3_casos/run_one.mjs -v 2`

3. **Navegador:** la pestaña del ejercicio 3 en la demo importa el mismo `TTLCache` y permite jugar con get/set/getOrFetch.

## Tabla rápida

| Requisito | Implementación |
|-----------|----------------|
| `get` / `set` / `delete` | `Map` + heap |
| Expirado en `get` → `null` y borrar | Comprobación de `expiresAt` en `get` |
| `getOrFetch` async | Miss → `fetchFn` → `set` |
| `maxSize`, echar quien expira antes | Heap + `_evictSoonestValidEntry` |
| Thundering herd | `_inFlight` |

## En la sesión en vivo

Lleva localizados: `getOrFetch`, `_inFlight`, heap (`_heapPush` / evicción). Caso real: `node ejercicio_3_casos/run_one.mjs -v` sobre un caso verde para narrar el flujo en consola.
