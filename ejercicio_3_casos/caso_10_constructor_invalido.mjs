import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo =
  '10 — [caso rojo] constructor: espera TypeError en vez de RangeError';
export const debeFallar = true;

export async function run() {
  step('Intentar new TTLCache({ maxSize: 0 })');
  step('Implementación buena lanza RangeError; este caso (rojo) pide assert.throws(..., TypeError)');
  assert.throws(() => new TTLCache({ maxSize: 0 }), TypeError);
}
