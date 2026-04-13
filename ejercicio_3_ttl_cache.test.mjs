/**
 * Pruebas manuales del TTLCache. Ejecutar desde la raíz del repo:
 *   node ejercicio_3_ttl_cache.test.mjs
 */
import assert from 'node:assert/strict';
import { TTLCache } from './ejercicio_3_ttl_cache.mjs';

function test(name, fn) {
  try {
    fn();
    console.log('OK:', name);
  } catch (e) {
    console.error('FAIL:', name);
    throw e;
  }
}

// --- get / set / delete + expiración lazy en get
test('get devuelve valor y get expirado borra y devuelve null', async () => {
  const c = new TTLCache({ maxSize: 10 });
  c.set('k', { a: 1 }, 60_000);
  assert.deepEqual(c.get('k'), { a: 1 });
  c.set('k2', 1, 1);
  await new Promise((r) => setTimeout(r, 15));
  assert.equal(c.get('k2'), null);
  assert.equal(c.get('k2'), null);
});

test('delete quita la clave', () => {
  const c = new TTLCache({ maxSize: 10 });
  c.set('x', 1, 60_000);
  c.delete('x');
  assert.equal(c.get('x'), null);
});

// --- maxSize: expulsa quien expira antes (no LRU por orden de inserción)
test('maxSize evicción por próxima expiración', () => {
  const c = new TTLCache({ maxSize: 2 });
  c.set('a', 1, 100_000);
  c.set('b', 2, 10_000);
  c.set('c', 3, 100_000);
  assert.equal(c.get('a'), 1);
  assert.equal(c.get('b'), null);
  assert.equal(c.get('c'), 3);
});

// --- getOrFetch + thundering herd
test('getOrFetch: una sola fetch concurrente por clave', async () => {
  let n = 0;
  const c = new TTLCache({ maxSize: 10 });
  const slow = async () => {
    n += 1;
    await new Promise((r) => setTimeout(r, 30));
    return 'v';
  };
  const [r1, r2, r3] = await Promise.all([
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
    c.getOrFetch('w', slow, 60_000),
  ]);
  assert.equal(r1, 'v');
  assert.equal(r2, 'v');
  assert.equal(r3, 'v');
  assert.equal(n, 1);
});

test('getOrFetch usa cache en segundo hit', async () => {
  let n = 0;
  const c = new TTLCache({ maxSize: 10 });
  const fn = async () => {
    n += 1;
    return 7;
  };
  assert.equal(await c.getOrFetch('z', fn, 60_000), 7);
  assert.equal(await c.getOrFetch('z', fn, 60_000), 7);
  assert.equal(n, 1);
});

test('constructor rechaza maxSize < 1', () => {
  assert.throws(() => new TTLCache({ maxSize: 0 }), RangeError);
});

console.log('\nTodas las pruebas pasaron.\n');
