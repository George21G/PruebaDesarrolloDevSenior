import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo = '03 — delete quita la entrada';
export const debeFallar = false;

export async function run() {
  step('Crear TTLCache({ maxSize: 10 })');
  const c = new TTLCache({ maxSize: 10 });
  step("set('x', 42, ttl=60_000ms)");
  c.set('x', 42, 60_000);
  step("delete('x')");
  c.delete('x');
  step("get('x') — debe ser null tras borrar");
  assert.equal(c.get('x'), null);
  step('Aserción OK');
}
