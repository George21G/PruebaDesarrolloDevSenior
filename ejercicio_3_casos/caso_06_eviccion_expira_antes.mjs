import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo =
  '06 — [caso rojo] asume LRU por orden: espera que siga existiendo b';
export const debeFallar = true;

export async function run() {
  step('Crear TTLCache({ maxSize: 2 }) — caben solo 2 entradas');
  const c = new TTLCache({ maxSize: 2 });
  step("set('a', 1, ttl=100s) — expira más tarde");
  c.set('a', 1, 100_000);
  step("set('b', 2, ttl=10s) — expira antes que a y c");
  c.set('b', 2, 10_000);
  step("set('c', 3, ttl=100s) — desborda maxSize: cache correcto expulsa quien expira antes (b)");
  c.set('c', 3, 100_000);
  step('Este caso (rojo) asume LRU por orden y espera get(b)===2; la implementación buena devuelve null para b');
  assert.equal(c.get('a'), 1);
  assert.equal(c.get('b'), 2);
  assert.equal(c.get('c'), 3);
}
