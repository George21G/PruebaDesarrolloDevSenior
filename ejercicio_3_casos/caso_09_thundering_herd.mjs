import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo =
  '09 — [caso rojo] thundering herd: espera un fetchFn por llamada concurrente';
export const debeFallar = true;

export async function run() {
  let n = 0;
  step('Crear TTLCache y fetch lento (~25ms) que incrementa n y devuelve 7');
  const c = new TTLCache({ maxSize: 10 });
  const slow = async () => {
    n += 1;
    await new Promise((r) => setTimeout(r, 25));
    return 7;
  };
  step('Lanzar 5× getOrFetch("w", slow) en paralelo (Promise.all)');
  const results = await Promise.all([
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
  ]);
  step('Todos los resultados deben ser 7', results);
  assert.ok(results.every((v) => v === 7));
  step('Caso rojo: assert n===5 (un fetch por llamada); implementación buena deduplica → n===1');
  assert.equal(n, 5);
}
