import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo = '05 — set con misma clave sobrescribe el valor';
export const debeFallar = false;

export async function run() {
  step('Crear TTLCache({ maxSize: 10 })');
  const c = new TTLCache({ maxSize: 10 });
  step("set('k', 1, ttl=60_000ms)");
  c.set('k', 1, 60_000);
  step("set('k', 2, ttl=60_000ms) — misma clave, nuevo valor y TTL");
  c.set('k', 2, 60_000);
  step("get('k') — debe ser 2, no 1");
  assert.equal(c.get('k'), 2);
  step('Aserción OK');
}
