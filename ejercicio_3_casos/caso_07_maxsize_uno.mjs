import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo =
  '07 — [caso rojo] maxSize 1 pero espera conservar la clave más antigua';
export const debeFallar = true;

export async function run() {
  step('Crear TTLCache({ maxSize: 1 })');
  const c = new TTLCache({ maxSize: 1 });
  step("set('a', 1) luego set('b', 2) — solo puede quedar una clave (la implementación buena deja b)");
  c.set('a', 1, 100_000);
  c.set('b', 2, 200_000);
  step('Caso rojo: exige get(a)===1 y get(b)===2 (imposible con maxSize 1 correcto)');
  assert.equal(c.get('a'), 1);
  assert.equal(c.get('b'), 2);
}
