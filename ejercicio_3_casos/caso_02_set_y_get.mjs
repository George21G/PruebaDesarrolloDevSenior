import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo = '02 — set y get devuelven el valor guardado';
export const debeFallar = false;

export async function run() {
  step('Crear TTLCache({ maxSize: 10 })');
  const c = new TTLCache({ maxSize: 10 });
  step("set('user:1', { name: 'Ana' }, ttl=60_000ms)");
  c.set('user:1', { name: 'Ana' }, 60_000);
  step("get('user:1') — debe devolver el mismo objeto guardado");
  const got = c.get('user:1');
  step('Valor leído', got);
  assert.deepEqual(got, { name: 'Ana' });
  step('Aserción deepEqual OK');
}
