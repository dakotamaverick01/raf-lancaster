// Half-resolution glow layer for big soft see-through effects (searchlight cones, smoke, fire glows).
// Objects on GLOW_LAYER (2) render into a half-res RGBA HalfFloat target with opaque-cockpit depth
// occlusion (layer 3), then composite over the sharp scene before bloom.
// ?glow=full draws GLOW_LAYER directly at full resolution so the bench can compare.
import * as THREE from 'three';

export const GLOW_LAYER = 2;
export const OCCLUDER_LAYER = 3;

export function createGlow(ctx) {
  const { renderer, scene, camera } = ctx;
  const params = new URLSearchParams(location.search);
  let forceFull = params.get('glow') === 'full';

  const w = Math.max(1, window.innerWidth);
  const h = Math.max(1, window.innerHeight);
  const pr = renderer.getPixelRatio();

  const glowRT = new THREE.WebGLRenderTarget(
    Math.max(1, Math.floor(w * pr * 0.5)),
    Math.max(1, Math.floor(h * pr * 0.5)),
    {
      type: THREE.HalfFloatType,
      format: THREE.RGBAFormat,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: true,
      stencilBuffer: false,
    },
  );

  const depthOnlyMat = new THREE.MeshBasicMaterial({
    colorWrite: false,
    depthWrite: true,
    side: THREE.DoubleSide,
  });

  // Tag opaque inside meshes (fuselage, structure, floor, and crew farMesh) as occluders on layer 3
  // so half-res outside searchlights/smoke/fires never bleed through cockpit walls or crewmen.
  // Runs again once async-loaded crewmen finish appearing in ctx.crew.men.
  let taggedCrew = -1;
  function tagOccluders() {
    if (!ctx.plane) return;
    ctx.plane.traverse((o) => {
      if (!o.isMesh) return;
      if (o.name === 'man_near') return; // man_far covers crew silhouette cheaply
      const mat = Array.isArray(o.material) ? o.material[0] : o.material;
      if (!mat || mat.transparent) return;
      o.layers.enable(OCCLUDER_LAYER);
    });
    taggedCrew = ctx.crew?.men?.length ?? 0;
  }
  tagOccluders();

  // Keep GLOW_LAYER off the sharp pass unless full-res mode is active.
  function syncCameraLayers() {
    camera.layers.enable(0);
    if (forceFull) camera.layers.enable(GLOW_LAYER);
    else camera.layers.disable(GLOW_LAYER);
  }
  syncCameraLayers();

  const clearCol = new THREE.Color(0x000000);
  const prevClear = new THREE.Color();

  const api = {
    texture: glowRT.texture,
    get isFull() { return forceFull; },
    setFull(v) {
      forceFull = !!v;
      syncCameraLayers();
    },
    setSize(width, height) {
      const ratio = renderer.getPixelRatio();
      glowRT.setSize(
        Math.max(1, Math.floor(width * ratio * 0.5)),
        Math.max(1, Math.floor(height * ratio * 0.5)),
      );
    },
    render() {
      syncCameraLayers();
      if (forceFull) return false;
      if ((ctx.crew?.men?.length ?? 0) !== taggedCrew) tagOccluders();

      const prevTarget = renderer.getRenderTarget();
      const prevAutoClear = renderer.autoClear;
      const prevMask = camera.layers.mask;
      const prevOverride = scene.overrideMaterial;
      const prevBg = scene.background;
      const prevFog = scene.fog;
      const prevAlpha = renderer.getClearAlpha();
      renderer.getClearColor(prevClear);

      renderer.setRenderTarget(glowRT);
      renderer.autoClear = false;
      renderer.setClearColor(clearCol, 0);
      renderer.clear(true, true, false);

      // 1. Cheap depth-only prepass of opaque interior walls (half-res, no fragment shading).
      scene.background = null;
      scene.fog = null;
      scene.overrideMaterial = depthOnlyMat;
      camera.layers.set(OCCLUDER_LAYER);
      renderer.render(scene, camera);

      // 2. Render big soft see-through effects on GLOW_LAYER into the half-res buffer.
      scene.overrideMaterial = null;
      camera.layers.set(GLOW_LAYER);
      renderer.render(scene, camera);

      // Restore renderer & scene state.
      camera.layers.mask = prevMask;
      scene.overrideMaterial = prevOverride;
      scene.background = prevBg;
      scene.fog = prevFog;
      renderer.setClearColor(prevClear, prevAlpha);
      renderer.autoClear = prevAutoClear;
      renderer.setRenderTarget(prevTarget);
      return true;
    },
    dispose() {
      glowRT.dispose();
      depthOnlyMat.dispose();
    },
  };

  ctx.glow = api;
  return api;
}

// Helper for additive materials placed on GLOW_LAYER so they add RGB without overwriting alpha.
export function setGlowAdditive(mat) {
  mat.transparent = true;
  mat.blending = THREE.CustomBlending;
  mat.blendEquation = THREE.AddEquation;
  mat.blendSrc = THREE.OneFactor;
  mat.blendDst = THREE.OneFactor;
  mat.blendEquationAlpha = THREE.AddEquation;
  mat.blendSrcAlpha = THREE.ZeroFactor;
  mat.blendDstAlpha = THREE.OneFactor;
  mat.depthWrite = false;
  return mat;
}
