// Shared external flash lighting (no live Three.js lights): fires, flak and searchlights
// drive ctx.flash = { warm, warmStrength, cold, coldStrength, dir }.
// Every inside and crew material adds this cheap directional term via onBeforeCompile.
import * as THREE from 'three';

const FLASH_VERT_DECL = `
varying vec3 vFlashWorldN;
`;

const FLASH_VERT_BODY = `
vFlashWorldN = normalize(mat3(modelMatrix) * objectNormal);
`;

const FLASH_FRAG_DECL = `
varying vec3 vFlashWorldN;
uniform vec3 uFlashWarm;
uniform float uFlashWarmStr;
uniform vec3 uFlashCold;
uniform float uFlashColdStr;
uniform vec3 uFlashDir;
uniform float uFlashGain;
uniform float uFlashWrap;
`;

const FLASH_FRAG_BODY = `
{
  vec3 fN = normalize(vFlashWorldN);
  float fDot = max(dot(fN, normalize(uFlashDir)), 0.0);
  float fWrap = fDot * (1.0 - uFlashWrap) + uFlashWrap;   // low wrap = burst lights one side, the other stays dark
  vec3 fLight = (uFlashWarm * uFlashWarmStr + uFlashCold * uFlashColdStr) * fWrap;
  outgoingLight += fLight * diffuseColor.rgb * uFlashGain;
}
`;

export function initFlash(ctx) {
  if (ctx.flash) return ctx.flash;
  ctx.flash = {
    warm: new THREE.Color(0xff7824),
    warmStrength: 0.45,
    cold: new THREE.Color(0x9ec8ff),
    coldStrength: 0.0,
    dir: new THREE.Vector3(0.25, -0.45, -0.85).normalize(),
  };
  ctx.flashUniforms = {
    uFlashWarm: { value: ctx.flash.warm.clone() },
    uFlashWarmStr: { value: ctx.flash.warmStrength },
    uFlashCold: { value: ctx.flash.cold.clone() },
    uFlashColdStr: { value: ctx.flash.coldStrength },
    uFlashDir: { value: ctx.flash.dir.clone() },
    uFlashGain: { value: ctx.night?.flash ?? 1 },
    uFlashWrap: { value: ctx.night?.wrap ?? 0.22 },   // per-view night lighting (lanc-inside.js NIGHT)
  };
  return ctx.flash;
}

export function attachFlashShader(material, ctx, cacheTag = 'lancflash') {
  initFlash(ctx);
  const prevCompile = material.onBeforeCompile;
  const prevKey = material.customProgramCacheKey;
  material.onBeforeCompile = (shader, renderer) => {
    if (prevCompile) prevCompile.call(material, shader, renderer);
    Object.assign(shader.uniforms, ctx.flashUniforms);
    shader.vertexShader = shader.vertexShader
      .replace('#include <common>', '#include <common>' + FLASH_VERT_DECL)
      .replace('#include <defaultnormal_vertex>', FLASH_VERT_BODY + '\n#include <defaultnormal_vertex>');
    shader.fragmentShader = shader.fragmentShader
      .replace('#include <common>', '#include <common>' + FLASH_FRAG_DECL)
      .replace('#include <opaque_fragment>', FLASH_FRAG_BODY + '\n#include <opaque_fragment>');
  };
  material.customProgramCacheKey = () => (prevKey ? prevKey.call(material) + '+' : '') + cacheTag;
  return material;
}

export function create(ctx) {
  const flash = initFlash(ctx);
  const u = ctx.flashUniforms;

  return {
    update(dt, t) {
      // Slow test flicker until NEON-002 takes over (sets ctx.flashControlled = true).
      if (!ctx.flashControlled) {
        const pulse = 0.5 + 0.5 * Math.sin(t * 1.45) * Math.sin(t * 0.63 + 0.8);
        const pop = Math.pow(Math.max(0, Math.sin(t * 2.1 + 1.2)), 8) * 0.65;
        flash.warm.setHex(0xff7422);
        flash.warmStrength = 0.28 + pulse * 0.42 + pop;

        // Occasional cool searchlight sweep across the canopy.
        const sweep = Math.pow(Math.max(0, Math.sin(t * 0.52)), 6);
        flash.cold.setHex(0x9ecaff);
        flash.coldStrength = sweep * 0.62;

        const az = Math.sin(t * 0.45) * 0.75;
        flash.dir.set(Math.sin(az), -0.35 + sweep * 0.55, ctx.view === 'rear' ? 0.82 : -0.82).normalize();
      }
      u.uFlashWarm.value.copy(flash.warm);
      u.uFlashWarmStr.value = flash.warmStrength;
      u.uFlashCold.value.copy(flash.cold);
      u.uFlashColdStr.value = flash.coldStrength;
      u.uFlashDir.value.copy(flash.dir);
    },
  };
}
