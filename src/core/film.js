// Final film look ("Night raid", 13 Dec): the whole post chain in ONE full-screen pass plus a tiny bloom chain.
// Replaces the Whiskey 7 chain (glow composite, UnrealBloom, OutputPass, grade = 4 full-screen passes + 11 bloom
// passes at half res) with: scene (4x MSAA HalfFloat) -> bloom prefilter at 1/4 res -> 4 down + 4 up at 1/8..1/64
// -> one final pass to the screen: half-res glow layer, bloom, red halation, AgX tone map, grade, vignette, grain.
// Same look controls as post.js's grades; ?film=classic keeps the old chain, ?ab shows old | new side by side.
import * as THREE from 'three';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { createGlow } from './glow.js';

// The night grade. Built from Whiskey 7's "War film" (owner's pick, 5 Dec), tuned for a night raid:
// cooler blue-grey moonlit shadows instead of green-grey, colour kept in bright things (red/green markers,
// fires, flak) while the dark stays nearly monochrome, red film halation round every bright light.
export const NIGHT = {
  name: 'Night raid',
  threshold: 0.34, knee: 0.10, bloom: 0.62,
  halation: 0.55, halTint: [1.0, 0.34, 0.12],
  lift: -0.006, gamma: 1.05, gain: 1.10, contrast: 1.14,
  sat: 0.50, satHi: 0.95,                 // saturation in the dark / in the bright
  shadowTint: [0.80, 0.93, 1.08], highlightTint: [1.12, 1.03, 0.86],
  vigInner: 0.15, vigOuter: 0.64, vigStrength: 0.46,
  chroma: 0.0022, grain: 0.10, flicker: 0.012,
};

const VERT = /* glsl */ `varying vec2 vUv; void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

// 4 bilinear taps covering 4x4 source texels: steady bloom from tiny sparks, no shimmer.
const PREFILTER = /* glsl */ `
  uniform sampler2D tScene, tGlow; uniform vec2 uTexel; uniform float uThreshold, uKnee, uUseGlow;
  varying vec2 vUv;
  vec3 hdr(vec2 uv) {
    vec3 s = texture2D(tScene, uv).rgb;
    vec4 g = texture2D(tGlow, uv) * uUseGlow;
    return s * (1.0 - clamp(g.a, 0.0, 1.0)) + g.rgb;
  }
  void main() {
    vec3 c = 0.25 * (hdr(vUv + uTexel * vec2(-1.0, -1.0)) + hdr(vUv + uTexel * vec2(1.0, -1.0))
                   + hdr(vUv + uTexel * vec2(-1.0, 1.0)) + hdr(vUv + uTexel * vec2(1.0, 1.0)));
    float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
    float w = smoothstep(uThreshold - uKnee, uThreshold + uKnee, l);
    gl_FragColor = vec4(min(c * w, vec3(64.0)), 1.0);
  }`;

const DOWN = /* glsl */ `
  uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
  void main() {
    gl_FragColor = 0.25 * (texture2D(tSrc, vUv + uTexel * vec2(-1.0, -1.0)) + texture2D(tSrc, vUv + uTexel * vec2(1.0, -1.0))
                         + texture2D(tSrc, vUv + uTexel * vec2(-1.0, 1.0)) + texture2D(tSrc, vUv + uTexel * vec2(1.0, 1.0)));
  }`;

// Tent upsample of the smaller level, added to this level.
const UP = /* glsl */ `
  uniform sampler2D tSrc, tLow; uniform vec2 uTexel; uniform float uSpread; varying vec2 vUv;
  void main() {
    vec4 low = 0.25 * (texture2D(tLow, vUv + uTexel * vec2(-1.0, -1.0)) + texture2D(tLow, vUv + uTexel * vec2(1.0, -1.0))
                     + texture2D(tLow, vUv + uTexel * vec2(-1.0, 1.0)) + texture2D(tLow, vUv + uTexel * vec2(1.0, 1.0)));
    gl_FragColor = texture2D(tSrc, vUv) + low * uSpread;
  }`;

const FINAL = /* glsl */ `
  uniform sampler2D tScene, tGlow, tBloom, tHal;
  uniform float uUseGlow, uBloom, uHal, uLift, uGamma, uGain, uContrast, uSat, uSatHi;
  uniform vec3 uHalTint, uShadowTint, uHighlightTint;
  uniform float uVigInner, uVigOuter, uVigStrength, uChroma, uGrain, uFlicker, uTime;
  varying vec2 vUv;
  float hash12(vec2 p) { vec3 p3 = fract(vec3(p.xyx) * 0.1031); p3 += dot(p3, p3.yzx + 33.33); return fract((p3.x + p3.y) * p3.z); }
  void main() {
    vec2 d = vUv - 0.5; float r2 = dot(d, d);
    vec2 ca = d * (r2 * uChroma * 4.0);
    vec3 c = vec3(texture2D(tScene, vUv + ca).r, texture2D(tScene, vUv).g, texture2D(tScene, vUv - ca).b);
    vec4 g = texture2D(tGlow, vUv) * uUseGlow;
    c = c * (1.0 - clamp(g.a, 0.0, 1.0)) + g.rgb;
    c += texture2D(tBloom, vUv).rgb * uBloom;
    vec3 h = texture2D(tHal, vUv).rgb;
    c += uHalTint * dot(h, vec3(0.3333)) * uHal;          // film halation: a red-orange fringe round bright lights

    float seed = floor(uTime * 24.0);
    c *= 1.0 + (hash12(vec2(seed, 7.0)) - 0.5) * uFlicker; // projector flicker, 24 fps
    #ifdef TONE_MAPPING
      c = toneMapping(c);
    #endif
    c = sRGBTransferOETF(vec4(clamp(c, 0.0, 1.0), 1.0)).rgb;

    c = max(vec3(0.0), c * uGain + uLift * (1.0 - c));
    c = pow(max(c, vec3(1e-5)), vec3(1.0 / uGamma));
    c = clamp((c - 0.5) * uContrast + 0.5, 0.0, 1.0);
    float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
    c = mix(vec3(lum), c, mix(uSat, uSatHi, smoothstep(0.25, 0.8, lum)));
    float shMask = smoothstep(0.55, 0.0, lum) * smoothstep(0.0, 0.06, lum);
    float hiMask = smoothstep(0.35, 0.95, lum);
    c *= mix(vec3(1.0), uShadowTint, shMask);
    c *= mix(vec3(1.0), uHighlightTint, hiMask);
    c = clamp(c, 0.0, 1.0);
    c *= 1.0 - smoothstep(uVigInner, uVigOuter, r2) * uVigStrength;

    float lp = dot(c, vec3(0.2126, 0.7152, 0.0722));
    float env = smoothstep(0.0, 0.05, lp) * (1.0 - 0.55 * smoothstep(0.55, 1.0, lp));
    float n = hash12(gl_FragCoord.xy + fract(seed * 0.6180339) * 1024.0) - 0.5;
    gl_FragColor = vec4(clamp(c + n * uGrain * env, 0.0, 1.0), 1.0);
  }`;

const LEVELS = 5; // 1/4, 1/8, 1/16, 1/32, 1/64 of the screen

export function createFilm(ctx, opts = {}) {
  const { renderer, scene, camera } = ctx;
  const spec = { ...NIGHT, ...(opts.spec || {}) };
  renderer.toneMapping = THREE.AgXToneMapping;

  // 2x MSAA (13 Dec, slow-frame fix): the 4x HalfFloat buffer + resolve is heavy on a phone at pr 1.5 and the
  // grain hides the edge difference. ?msaa=4 brings 4x back to compare.
  const want = new URLSearchParams(location.search).get('msaa') === '4' ? 4 : 2;
  const samples = renderer.capabilities.isWebGL2 ? Math.min(want, renderer.capabilities.maxSamples || 4) : 0;
  const rtOpts = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false };
  const sceneRT = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples });
  const down = [], up = [];
  for (let i = 0; i < LEVELS; i++) {
    down.push(new THREE.WebGLRenderTarget(1, 1, rtOpts));
    if (i < LEVELS - 1) up.push(new THREE.WebGLRenderTarget(1, 1, rtOpts));
  }
  const glow = opts.glow || createGlow(ctx);

  const mat = (fs, uniforms) => new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: fs, uniforms, depthTest: false, depthWrite: false });
  const pre = mat(PREFILTER, { tScene: { value: sceneRT.texture }, tGlow: { value: glow.texture }, uTexel: { value: new THREE.Vector2() },
    uThreshold: { value: spec.threshold }, uKnee: { value: spec.knee }, uUseGlow: { value: 1 } });
  const dn = mat(DOWN, { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } });
  const upM = mat(UP, { tSrc: { value: null }, tLow: { value: null }, uTexel: { value: new THREE.Vector2() }, uSpread: { value: 0.85 } });
  const v3 = (a) => new THREE.Vector3(...a);
  const fin = mat(FINAL, {
    tScene: { value: sceneRT.texture }, tGlow: { value: glow.texture }, tBloom: { value: up[0].texture }, tHal: { value: down[0].texture },
    uUseGlow: { value: 1 }, uBloom: { value: spec.bloom * 0.7 }, uHal: { value: spec.halation }, uHalTint: { value: v3(spec.halTint) },
    uLift: { value: spec.lift }, uGamma: { value: spec.gamma }, uGain: { value: spec.gain }, uContrast: { value: spec.contrast },
    uSat: { value: spec.sat }, uSatHi: { value: spec.satHi }, uShadowTint: { value: v3(spec.shadowTint) }, uHighlightTint: { value: v3(spec.highlightTint) },
    uVigInner: { value: spec.vigInner }, uVigOuter: { value: spec.vigOuter }, uVigStrength: { value: spec.vigStrength },
    uChroma: { value: spec.chroma }, uGrain: { value: spec.grain }, uFlicker: { value: spec.flicker }, uTime: { value: 0 },
  });
  const quad = new FullScreenQuad(pre);

  function setSize(w, h) {
    const pr = renderer.getPixelRatio();
    const W = Math.max(1, Math.floor(w * pr)), H = Math.max(1, Math.floor(h * pr));
    sceneRT.setSize(W, H);
    for (let i = 0; i < LEVELS; i++) {
      const s = 4 << i;
      down[i].setSize(Math.max(1, Math.round(W / s)), Math.max(1, Math.round(H / s)));
      if (up[i]) up[i].setSize(Math.max(1, Math.round(W / s)), Math.max(1, Math.round(H / s)));
    }
    pre.uniforms.uTexel.value.set(1 / W, 1 / H);
    glow.setSize?.(w, h);
  }
  setSize(window.innerWidth, window.innerHeight);

  function pass(material, target) { quad.material = material; renderer.setRenderTarget(target); quad.render(renderer); }

  ctx.post = { grade: 'night', enabled: true, film: true, spec, uniforms: fin.uniforms };

  return {
    render(scissorFrom = 0) {
      const useHalf = glow.render();
      pre.uniforms.uUseGlow.value = fin.uniforms.uUseGlow.value = useHalf ? 1 : 0;
      const prevTarget = renderer.getRenderTarget();
      renderer.setRenderTarget(sceneRT);
      renderer.render(scene, camera);

      pass(pre, down[0]);
      for (let i = 1; i < LEVELS; i++) {
        dn.uniforms.tSrc.value = down[i - 1].texture;
        dn.uniforms.uTexel.value.set(0.5 / down[i - 1].width, 0.5 / down[i - 1].height);
        pass(dn, down[i]);
      }
      for (let i = LEVELS - 2; i >= 0; i--) {
        const low = i === LEVELS - 2 ? down[LEVELS - 1] : up[i + 1];
        upM.uniforms.tSrc.value = down[i].texture;
        upM.uniforms.tLow.value = low.texture;
        upM.uniforms.uTexel.value.set(0.5 / low.width, 0.5 / low.height);
        pass(upM, up[i]);
      }

      fin.uniforms.uTime.value = performance.now() * 0.001;
      if (scissorFrom > 0) {   // ?ab: draw only the right-hand part of the screen
        renderer.setScissor(scissorFrom, 0, window.innerWidth - scissorFrom, window.innerHeight);
        renderer.setScissorTest(true);
      }
      pass(fin, null);
      renderer.setScissorTest(false);
      renderer.setRenderTarget(prevTarget);
    },
    setSamples(n) { if (sceneRT.samples !== n) { sceneRT.samples = n; sceneRT.dispose(); } },
    setSize,
  };
}
