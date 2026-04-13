import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo = '01 — get sin clave devuelve null';
export const debeFallar = false;

export async function run() {
  step('Crear TTLCache({ maxSize: 10 })');
  const c = new TTLCache({ maxSize: 10 });
  step("get('inexistente') — clave que nunca se guardó");
  const v = c.get('inexistente');
  step('Comprobar: resultado === null', v);
  assert.equal(v, null);
  step('Aserción OK');
}
