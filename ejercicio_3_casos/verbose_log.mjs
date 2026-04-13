/** Activo cuando run_one.mjs pone EJ3_VERBOSE=1 (flags -v / --verbose). */

export function step(msg, detalle) {
  if (process.env.EJ3_VERBOSE !== '1') return;
  if (detalle !== undefined) {
    console.log(`  │ ${msg}`, detalle);
  } else {
    console.log(`  │ ${msg}`);
  }
}
