/**
 * Ejecuta los 10 casos del ejercicio 3 (5 exitosos + 5 fallidos intencionales).
 * Desde la raíz del repo:
 *   node ejercicio_3_casos/run_all.mjs
 * Un solo caso: node ejercicio_3_casos/run_one.mjs 3
 */
import * as c01 from './caso_01_get_sin_clave.mjs';
import * as c02 from './caso_02_set_y_get.mjs';
import * as c03 from './caso_03_delete.mjs';
import * as c04 from './caso_04_get_expirado.mjs';
import * as c05 from './caso_05_set_sobrescribe.mjs';
import * as c06 from './caso_06_eviccion_expira_antes.mjs';
import * as c07 from './caso_07_maxsize_uno.mjs';
import * as c08 from './caso_08_get_or_fetch_hit.mjs';
import * as c09 from './caso_09_thundering_herd.mjs';
import * as c10 from './caso_10_constructor_invalido.mjs';

const casos = [c01, c02, c03, c04, c05, c06, c07, c08, c09, c10];

let exitososOk = 0;
let exitososMal = 0;
let fallidosEsperados = 0;
let fallidosInesperados = 0;

for (const mod of casos) {
  const debeFallar = mod.debeFallar === true;
  const { titulo } = mod;
  try {
    await mod.run();
    if (debeFallar) {
      console.error('ERROR: era caso rojo pero pasó las aserciones:', titulo);
      fallidosInesperados += 1;
    } else {
      console.log('OK (exitoso):', titulo);
      exitososOk += 1;
    }
  } catch (e) {
    if (debeFallar) {
      console.log('FAIL (esperado, caso rojo):', titulo);
      fallidosEsperados += 1;
    } else {
      console.error('FAIL (exitoso):', titulo);
      console.error(e);
      exitososMal += 1;
    }
  }
}

console.log(
  `\nResumen: ${exitososOk}/5 exitosos OK; ${fallidosEsperados}/5 fallidos intencionales (aserción incorrecta, fallo esperado).\n`,
);

if (exitososMal > 0 || fallidosInesperados > 0) {
  process.exitCode = 1;
}
