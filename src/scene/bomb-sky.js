// Exterior bomb-run sky coordinator (NEON-002):
// Owns 24 searchlight cones, 3x heavy flak bursts, light-flak tracers, photoflash pulse (~20 s),
// and drives NEON-001's ctx.flash (warm fire/flak glow + cold searchlight/photoflash sweeps).
import * as THREE from 'three';
import { createBeams } from './bomb-beams.js';
import { createBursts } from './bomb-bursts.js';
import { createTracers } from './bomb-tracers.js';

const GROUND_Y = -950;
const PHOTOFLASH_PERIOD = 20;

export function create(ctx) {
  const load = ctx.load || 1;
  const gY = ctx.ground?.groundY ?? GROUND_Y;

  const skyRoot = new THREE.Group();
  skyRoot.name = 'bombSkyGroup';
  ctx.scene.add(skyRoot);

  const flakRoot = new THREE.Group();
  flakRoot.name = 'flakGroup';
  skyRoot.add(flakRoot);

  let warmSpike = 0;
  const flashDir = new THREE.Vector3(0.2, -0.45, -0.85).normalize();

  const onCloseBurst = (x, y, z, strength, dist) => {
    const near = Math.max(0, Math.min(1, 1 - dist / 165));
    warmSpike = Math.min(2.2, warmSpike + (0.6 + near * 1.1) * strength);
    flashDir.set(x, y, z).normalize();
    if (ctx.motion) ctx.motion.bump(0.55 + near * 0.65, { near: 0.35 + near * 0.65 });
  };

  const beams = createBeams(skyRoot, ctx, gY);
  const bursts = createBursts(flakRoot, load, onCloseBurst);
  const tracers = createTracers(flakRoot, load, gY);

  ctx.benchTargets.searchlights = beams.group;
  ctx.benchTargets.flak = flakRoot;
  ctx.flashControlled = true;

  let photoClock = 6.0; // first photoflash ~14 s in, then every 20 s
  let photoSpike = 0;

  return {
    update(dt, t) {
      const sweepHit = beams.update(dt, t);
      bursts.update(dt);
      tracers.update(dt);

      // Periodic photoflash burst under the aircraft every ~20 s.
      photoClock += dt;
      if (photoClock >= PHOTOFLASH_PERIOD) {
        photoClock -= PHOTOFLASH_PERIOD;
        photoSpike = 1.9;
        flashDir.set(0, -1, 0);
      }
      photoSpike *= Math.exp(-dt * 4.5);
      warmSpike *= Math.exp(-dt * 5.2);

      // Drive ctx.flash without adding any live Three.js lights.
      const f = ctx.flash;
      if (f) {
        const fireBase = 0.28 + 0.08 * Math.sin(t * 2.3) + 0.05 * Math.sin(t * 5.1);
        f.warm.setHex(0xff7220);
        f.warmStrength = fireBase + warmSpike;
        f.cold.setHex(photoSpike > 0.25 ? 0xf2f6ff : 0x9ac8ff);
        f.coldStrength = Math.max(sweepHit * 0.72, photoSpike);
        if (warmSpike > 0.12 || photoSpike > 0.25) {
          f.dir.copy(flashDir);
        } else {
          const az = Math.sin(t * 0.42) * 0.7;
          f.dir.set(Math.sin(az), -0.45 + sweepHit * 0.55, ctx.view === 'rear' ? 0.75 : -0.75).normalize();
        }
      }
    },
  };
}
