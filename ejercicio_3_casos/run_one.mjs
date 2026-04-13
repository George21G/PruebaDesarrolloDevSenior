/**
 * Ejecuta un solo caso del ejercicio 3. Desde la raíz del repo:
 *   node ejercicio_3_casos/run_one.mjs 3
 *   node ejercicio_3_casos/run_one.mjs -v 4
 *   node ejercicio_3_casos/run_one.mjs caso_04_get_expirado.mjs --verbose
 *
 * Número 1–10 o nombre de archivo .mjs de esta carpeta.
 * -v / --verbose: muestra el flujo paso a paso del caso.
 */
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));

const FILES = [
  'caso_01_get_sin_clave.mjs',
  'caso_02_set_y_get.mjs',
  'caso_03_delete.mjs',
  'caso_04_get_expirado.mjs',
  'caso_05_set_sobrescribe.mjs',
  'caso_06_eviccion_expira_antes.mjs',
  'caso_07_maxsize_uno.mjs',
  'caso_08_get_or_fetch_hit.mjs',
  'caso_09_thundering_herd.mjs',
  'caso_10_constructor_invalido.mjs',
];

function resolveArg(raw) {
  const a = String(raw ?? '').trim();
  if (!a) return null;
  if (/^\d{1,2}$/.test(a)) {
    const n = parseInt(a, 10);
    if (n >= 1 && n <= 10) return FILES[n - 1];
    return null;
  }
  if (FILES.includes(a)) return a;
  const hit = FILES.find((f) => f === a || f.endsWith(a) || f.includes(a));
  return hit ?? null;
}

const argv = process.argv.slice(2);
const verbose = argv.some((a) => a === '-v' || a === '--verbose');
if (verbose) process.env.EJ3_VERBOSE = '1';
const posArgs = argv.filter((a) => a !== '-v' && a !== '--verbose');

const file = resolveArg(posArgs[0]);
if (!file) {
  console.error(
    'Uso: node ejercicio_3_casos/run_one.mjs [-v|--verbose] <1-10|archivo.mjs>\n' +
      '  -v, --verbose   imprime el flujo paso a paso del caso\n\n' +
      'Ejemplos: node ejercicio_3_casos/run_one.mjs 4\n' +
      '          node ejercicio_3_casos/run_one.mjs -v 2\n' +
      '          node ejercicio_3_casos/run_one.mjs caso_09_thundering_herd.mjs --verbose\n' +
      '\nCasos:\n' +
      FILES.map((f, i) => `  ${i + 1}. ${f}`).join('\n'),
  );
  process.exitCode = 1;
} else {
  const mod = await import(pathToFileURL(path.join(__dirname, file)).href);
  const debeFallar = mod.debeFallar === true;
  const { titulo } = mod;

  if (verbose) {
    console.log('\n╔══════════════════════════════════════════════════════════════╗');
    console.log(`║ ${file}`);
    console.log(`║ ${titulo}`);
    console.log(`║ Tipo: ${debeFallar ? 'caso rojo (aserción incorrecta a propósito)' : 'caso verde'}`);
    console.log('╚══════════════════════════════════════════════════════════════╝');
    console.log('Flujo:\n');
  }

  try {
    await mod.run();
    if (debeFallar) {
      console.error('ERROR: era caso rojo pero pasó las aserciones:', titulo);
      process.exitCode = 1;
    } else {
      if (verbose) console.log('  └─ Aserciones: todas pasaron.');
      console.log('\nOK (exitoso):', titulo);
    }
  } catch (e) {
    if (debeFallar) {
      if (verbose && e instanceof Error) {
        console.log(`  └─ Fallo esperado: ${e.name}: ${e.message.split('\n')[0]}`);
      }
      console.log('\nFAIL (esperado, caso rojo):', titulo);
    } else {
      if (verbose && e instanceof Error) {
        console.log(`  └─ Fallo inesperado: ${e.name}: ${e.message.split('\n')[0]}`);
      }
      console.error('\nFAIL (exitoso):', titulo);
      console.error(e);
      process.exitCode = 1;
    }
  }

  if (verbose) console.log('');
}
