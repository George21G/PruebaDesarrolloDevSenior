import assert from 'node:assert/strict';
import { TTLCache } from '../ejercicio_3_ttl_cache.mjs';
import { step } from './verbose_log.mjs';

export const titulo =
  '08 — [caso rojo] getOrFetch: espera que el segundo hit vuelva a llamar fetchFn';
export const debeFallar = true;

export async function run() {
  let n = 0;
  step('Crear TTLCache({ maxSize: 10 }) y fetchFn que incrementa n y devuelve "ok"');
  const c = new TTLCache({ maxSize: 10 });
  const fn = async () => {
    n += 1;
    return 'ok';
  };
  step('1.ª getOrFetch("z") — miss, ejecuta fetchFn');
  assert.equal(await c.getOrFetch('z', fn, 60_000), 'ok');
  step(`Tras 1.ª llamada: n=${n} (debería ser 1 con cache correcto)`);
  step('2.ª getOrFetch("z") — con cache correcto sería hit y n seguiría en 1');
  assert.equal(await c.getOrFetch('z', fn, 60_000), 'ok');
  step('Caso rojo: assert n===2 (espera dos fetch); implementación buena deja n===1');
  assert.equal(n, 2);
}
