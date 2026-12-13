// Post-processing. Default (13 Dec): the final "Night raid" film look in film.js (one full-screen pass).
// ?film=classic: Whiskey 7's chain below (4x MSAA HalfFloat -> half-res bloom -> tone mapping -> grade),
//   with ?grade=1|2|3 (1 "War film", picked 5 Dec). ?ab: classic on the left, film look on the right.
// ?post=0: plain render fallback.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { createGlow } from './glow.js';
import { createFilm } from './film.js';

const GLOW_COMPOSITE_SHADER = {
  name: 'glowComposite',
  uniforms: {
    tDiffuse: { value: null },
    tGlow: { value: null },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform sampler2D tGlow;
    varying vec2 vUv;
    void main() {
      vec4 sharp = texture2D(tDiffuse, vUv);
      vec4 glow = texture2D(tGlow, vUv);
      // Normal-blended smoke darkens sharp background via glow.a; additive beams/fires add RGB with a=0.
      gl_FragColor = vec4(sharp.rgb * (1.0 - clamp(glow.a, 0.0, 1.0)) + glow.rgb, sharp.a);
    }
  `,
};

const GRADES = {
  // 1, "War film": desaturated (~55%), hard contrast, crushed but not clipped blacks,
  // cool green-grey shadows, warm highlights, heavy grain, strong vignette.
  1: {
    name: 'War film',
    toneMapping: THREE.AgXToneMapping,
    bloom: { threshold: 0.34, strength: 0.68, radius: 0.34 },
    lift: -0.008,
    gamma: 1.04,
    gain: 1.12,
    contrast: 1.16,
    sat: 0.55,
    shadowTint: [0.84, 0.98, 0.90],
    highlightTint: [1.12, 1.04, 0.88],
    vigInner: 0.15,
    vigOuter: 0.64,
    vigStrength: 0.48,
    chroma: 0.0022,
    grain: 0.115,
  },
  // 2, "Modern AAA": richer colour, deep blacks, teal shadows, warm-orange highlights,
  // light grain, soft vignette, bloom a touch stronger.
  2: {
    name: 'Modern AAA',
    toneMapping: THREE.AgXToneMapping,
    bloom: { threshold: 0.30, strength: 0.85, radius: 0.40 },
    lift: -0.010,
    gamma: 1.02,
    gain: 1.08,
    contrast: 1.12,
    sat: 1.16,
    shadowTint: [0.72, 0.98, 1.16],
    highlightTint: [1.18, 1.00, 0.78],
    vigInner: 0.22,
    vigOuter: 0.72,
    vigStrength: 0.36,
    chroma: 0.0018,
    grain: 0.055,
  },
  // 3, "Polished current": today's colours, plus bloom, light grain and vignette.
  3: {
    name: 'Polished current',
    toneMapping: THREE.AgXToneMapping,
    bloom: { threshold: 0.34, strength: 0.55, radius: 0.32 },
    lift: 0.0,
    gamma: 1.0,
    gain: 1.02,
    contrast: 1.02,
    sat: 1.0,
    shadowTint: [1.0, 1.0, 1.0],
    highlightTint: [1.0, 1.0, 1.0],
    vigInner: 0.24,
    vigOuter: 0.74,
    vigStrength: 0.28,
    chroma: 0.0012,
    grain: 0.045,
  },
};

const GRADE_SHADER = {
  name: 'grade',
  uniforms: {
    tDiffuse: { value: null },
    uLift: { value: 0.0 },
    uGamma: { value: 1.0 },
    uGain: { value: 1.0 },
    uContrast: { value: 1.0 },
    uSat: { value: 1.0 },
    uShadowTint: { value: new THREE.Vector3(1, 1, 1) },
    uHighlightTint: { value: new THREE.Vector3(1, 1, 1) },
    uVigInner: { value: 0.2 },
    uVigOuter: { value: 0.7 },
    uVigStrength: { value: 0.35 },
    uChroma: { value: 0.0015 },
    uGrain: { value: 0.05 },
    uTime: { value: 0.0 },
  },
  vertexShader: /* glsl */ `
    varying vec2 vUv;
    void main() {
      vUv = uv;
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }
  `,
  fragmentShader: /* glsl */ `
    uniform sampler2D tDiffuse;
    uniform float uLift, uGamma, uGain, uContrast, uSat;
    uniform vec3 uShadowTint, uHighlightTint;
    uniform float uVigInner, uVigOuter, uVigStrength, uChroma, uGrain, uTime;
    varying vec2 vUv;

    float hash12(vec2 p) {
      vec3 p3 = fract(vec3(p.xyx) * 0.1031);
      p3 += dot(p3, p3.yzx + 33.33);
      return fract((p3.x + p3.y) * p3.z);
    }

    void main() {
      // Slight radial chromatic aberration at the frame edges only.
      vec2 d = vUv - 0.5;
      float r2 = dot(d, d);
      vec2 ca = d * (r2 * uChroma * 4.0);
      vec3 c = vec3(
        texture2D(tDiffuse, vUv + ca).r,
        texture2D(tDiffuse, vUv).g,
        texture2D(tDiffuse, vUv - ca).b
      );

      // Colour grade: lift / gamma / gain, contrast, saturation, shadow & highlight tints.
      c = max(vec3(0.0), c * uGain + uLift * (1.0 - c));
      c = pow(max(c, vec3(1e-5)), vec3(1.0 / uGamma));
      c = clamp((c - 0.5) * uContrast + 0.5, 0.0, 1.0);

      float lum = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(lum), c, uSat);

      // Split toning: shadow tint fades out near pure black so blacks stay black.
      float shMask = smoothstep(0.55, 0.0, lum) * smoothstep(0.0, 0.06, lum);
      float hiMask = smoothstep(0.35, 0.95, lum);
      c *= mix(vec3(1.0), uShadowTint, shMask);
      c *= mix(vec3(1.0), uHighlightTint, hiMask);
      c = clamp(c, 0.0, 1.0);

      // Vignette.
      float vig = 1.0 - smoothstep(uVigInner, uVigOuter, r2) * uVigStrength;
      c *= vig;

      // Animated luminance-aware film grain (24 fps cadence; protects pure blacks).
      float lumPost = dot(c, vec3(0.2126, 0.7152, 0.0722));
      float grainEnv = smoothstep(0.0, 0.05, lumPost) * (1.0 - 0.55 * smoothstep(0.55, 1.0, lumPost));
      float seed = fract(floor(uTime * 24.0) * 0.6180339) * 1024.0;
      float n = hash12(gl_FragCoord.xy + seed) - 0.5;
      c = clamp(c + n * uGrain * grainEnv, 0.0, 1.0);

      gl_FragColor = vec4(c, 1.0);
    }
  `,
};

function parseGrade(params) {
  const g = parseInt(params.get('grade'), 10);
  return GRADES[g] ? g : 1;
}

export function createPost(ctx) {
  const params = new URLSearchParams(location.search);
  const film = params.get('film');
  if (params.get('post') === '0' || film === 'classic') return createClassic(ctx);
  try {
    if (!params.has('ab')) return createFilm(ctx);
    const classic = createClassic(ctx);
    const next = createFilm(ctx, { glow: ctx.glow });
    const line = document.createElement('div');
    line.style.cssText = 'position:fixed;top:0;bottom:0;left:50%;width:2px;background:#c9a24a;z-index:5;pointer-events:none;';
    line.innerHTML = '<span style="position:absolute;top:6px;right:8px;color:#c9a24a;font:12px system-ui">BEFORE</span>' +
      '<span style="position:absolute;top:6px;left:8px;color:#c9a24a;font:12px system-ui">AFTER</span>';
    document.body.append(line);
    return {
      render() { classic.render(); next.render(Math.floor(window.innerWidth / 2)); },
      setSamples(n) { classic.setSamples?.(n); next.setSamples(n); },
      setSize(w, h) { classic.setSize(w, h); next.setSize(w, h); },
    };
  } catch (err) {
    console.warn('Film look unavailable, using the classic chain:', err);
    return createClassic(ctx);
  }
}

function createClassic(ctx) {
  const { renderer, scene, camera } = ctx;
  const params = new URLSearchParams(location.search);
  const grade = parseGrade(params);
  const plain = () => renderer.render(scene, camera);
  const fallback = { render: plain, setSize() {} };

  if (params.get('post') === '0') {
    ctx.post = { grade, enabled: false };
    return fallback;
  }

  try {
    const spec = GRADES[grade];
    const tm = params.get('tm');
    renderer.toneMapping =
      tm === 'aces' ? THREE.ACESFilmicToneMapping :
      tm === 'agx' ? THREE.AgXToneMapping :
      spec.toneMapping;

    const w = window.innerWidth, h = window.innerHeight;
    const pr = renderer.getPixelRatio();
    const samples = renderer.capabilities.isWebGL2
      ? Math.min(4, renderer.capabilities.maxSamples || 4)
      : 0;
    const rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, samples });

    const composer = new EffectComposer(renderer, rt);
    // P1-B: the composer clones rt for its second buffer; only the scene needs MSAA, not the tone-mapped copy.
    composer.renderTarget2.samples = 0;
    composer.setPixelRatio(pr);
    composer.setSize(w, h);

    const glow = createGlow(ctx);
    composer.addPass(new RenderPass(scene, camera));

    const glowPass = new ShaderPass(GLOW_COMPOSITE_SHADER);
    glowPass.name = 'glowComposite';
    glowPass.uniforms.tGlow.value = glow.texture;
    composer.addPass(glowPass);

    // UnrealBloomPass allocates its bright pass and mip 0 at half of the pass resolution.
    const bloom = new UnrealBloomPass(
      new THREE.Vector2(w, h),
      spec.bloom.strength,
      spec.bloom.radius,
      spec.bloom.threshold,
    );
    bloom.highPassUniforms.smoothWidth.value = 0.06;
    composer.addPass(bloom);

    composer.addPass(new OutputPass());

    const gradePass = new ShaderPass(GRADE_SHADER);
    gradePass.name = 'grade';
    const u = gradePass.uniforms;
    u.uLift.value = spec.lift;
    u.uGamma.value = spec.gamma;
    u.uGain.value = spec.gain;
    u.uContrast.value = spec.contrast;
    u.uSat.value = spec.sat;
    u.uShadowTint.value.set(...spec.shadowTint);
    u.uHighlightTint.value.set(...spec.highlightTint);
    u.uVigInner.value = spec.vigInner;
    u.uVigOuter.value = spec.vigOuter;
    u.uVigStrength.value = spec.vigStrength;
    u.uChroma.value = spec.chroma;
    u.uGrain.value = spec.grain;
    composer.addPass(gradePass);

    ctx.post = { grade, enabled: true };

    return {
      render() {
        const useHalf = glow.render();
        glowPass.enabled = useHalf;
        u.uTime.value = performance.now() * 0.001;
        composer.render();
      },
      setSamples(n) { if (rt.samples !== n) { rt.samples = n; rt.dispose(); } },   // ?bench msaa phase
      setSize(width, height) {
        const r = renderer.getPixelRatio();
        composer.setPixelRatio(r);
        composer.setSize(width, height);
        glow.setSize(width, height);
      },
    };
  } catch (err) {
    console.warn('Post-processing unavailable, falling back to plain render:', err);
    ctx.post = { grade, enabled: false };
    return fallback;
  }
}
