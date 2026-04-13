import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo = '04 — get en expirado devuelve null y elimina la entrada';
export const debeFallar = false;

export async function run() {
  step('Crear TTLCache({ maxSize: 10 })');
  const c = new TTLCache({ maxSize: 10 });
  step("set('k', 'v', ttl=5ms) — TTL muy corto para forzar expiración");
  c.set('k', 'v', 5);
  step('Esperar ~20ms (setTimeout) para que venza el TTL');
  await new Promise((r) => setTimeout(r, 20));
  step("get('k') — 1.ª vez: lazy expiry, debe devolver null y limpiar entrada");
  assert.equal(c.get('k'), null);
  step("get('k') — 2.ª vez: sigue null");
  assert.equal(c.get('k'), null);
  step('Aserciones OK');
}
