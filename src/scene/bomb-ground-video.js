// Pre-rendered looping video ground plane (NEON-003 A/B test against live 3D ground).
// 1 draw call, 1 VideoTexture, 0 live lights. Plays muted/playsinline on user tap.
// Does NOT modify main.js; Claude wires this in when ?ground=video is requested.
import * as THREE from 'three';

const VIDEO_SRC = 'assets/video/city-loop.mp4';
const POSTER_SRC = 'assets/video/city-poster.jpg';

// Matches NEON-002 target footprint: ~4 x 4 km burning town, 5.5 km below the bomber.
// Placed at y = -5500; outer pixels of the video fade to night black so ClampToEdge is seamless.
// Claude (merge): same place and size as NEON-002's live ground, so the A/B is fair and markers line up.
import { GROUND_Y } from './bomb-ground.js';
const GROUND_SIZE = 3800;
const SAMPLE_SIZE = 16;
const SAMPLE_INTERVAL = 0.25; // seconds between brightness samples (4 Hz)
const BASE_WARM_STRENGTH = 0.42;

export function create(ctx) {
  ctx.groundMode = 'video';

  // Current renderer.js sets camera.far = 4000, which clips a 5.5 km ground plane.
  // Raise far plane here if needed so the ground renders without requiring renderer.js edits.
  if (ctx.camera && ctx.camera.far < 18000) {
    ctx.camera.far = 18000;
    ctx.camera.updateProjectionMatrix();
  }

  // Create hidden looping HTMLVideoElement configured for mobile Safari inline autoplay.
  const video = document.createElement('video');
  video.src = VIDEO_SRC;
  video.poster = POSTER_SRC;
  video.muted = true;
  video.defaultMuted = true;
  video.loop = true;
  video.playsInline = true;
  video.preload = 'auto';
  video.crossOrigin = 'anonymous';
  video.setAttribute('muted', '');
  video.setAttribute('playsinline', '');
  video.setAttribute('webkit-playsinline', '');
  video.style.cssText = 'position:fixed;width:1px;height:1px;opacity:0;pointer-events:none;left:-9999px;';
  document.body.appendChild(video);

  // Single texture (VideoTexture) on a single unlit plane => 1 draw call, 0 lights.
  const texture = new THREE.VideoTexture(video);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.minFilter = THREE.LinearFilter;
  texture.magFilter = THREE.LinearFilter;
  texture.generateMipmaps = false;
  texture.wrapS = THREE.ClampToEdgeWrapping;
  texture.wrapT = THREE.ClampToEdgeWrapping;

  const geometry = new THREE.PlaneGeometry(GROUND_SIZE, GROUND_SIZE, 1, 1);
  geometry.rotateX(-Math.PI / 2);

  const material = new THREE.MeshBasicMaterial({
    map: texture,
    color: 0xffffff,
    fog: false,
    toneMapped: true,
    depthWrite: true,
  });

  const mesh = new THREE.Mesh(geometry, material);
  mesh.name = 'bombGroundVideo';
  mesh.position.set(0, GROUND_Y, 0);
  mesh.frustumCulled = false;
  mesh.renderOrder = -1;
  ctx.scene.add(mesh);

  if (!ctx.benchTargets) ctx.benchTargets = {};
  ctx.benchTargets.groundVideo = mesh;

  // Tiny offscreen canvas for cheap warm-glow sampling (allocated once, zero GC per frame).
  let sampleCanvas = null;
  let sampleCtx = null;
  try {
    sampleCanvas = document.createElement('canvas');
    sampleCanvas.width = SAMPLE_SIZE;
    sampleCanvas.height = SAMPLE_SIZE;
    sampleCtx = sampleCanvas.getContext('2d', { willReadFrequently: true });
  } catch {
    sampleCtx = null;
  }

  let playAttempted = false;
  let playSucceeded = false;
  let sampleTimer = 0;
  let targetWarm = BASE_WARM_STRENGTH;
  let smoothWarm = BASE_WARM_STRENGTH;

  function tryPlay() {
    if (playSucceeded || !video.paused) {
      playSucceeded = true;
      return;
    }
    playAttempted = true;
    const p = video.play();
    if (p && typeof p.then === 'function') {
      p.then(() => {
        playSucceeded = true;
      }).catch(() => {
        // Mobile Safari may reject before a direct gesture; next click/tap listener retries.
        playAttempted = false;
      });
    }
  }

  // Trigger playback directly inside the start-button click handler (or any first gesture)
  // so iOS Safari grants user-gesture playback permission.
  const goBtn = document.getElementById('go');
  const onGesture = () => {
    tryPlay();
    if (playSucceeded) {
      if (goBtn) goBtn.removeEventListener('click', onGesture);
      document.removeEventListener('pointerdown', onGesture);
    }
  };
  if (goBtn) goBtn.addEventListener('click', onGesture, { passive: true });
  document.addEventListener('pointerdown', onGesture, { passive: true });

  // Also kick off immediately if already started (e.g. direct harness reload).
  if (ctx.started) tryPlay();

  function sampleBrightness() {
    if (!sampleCtx || video.readyState < 2 || video.paused) {
      targetWarm = BASE_WARM_STRENGTH;
      return;
    }
    try {
      sampleCtx.drawImage(video, 0, 0, SAMPLE_SIZE, SAMPLE_SIZE);
      const data = sampleCtx.getImageData(0, 0, SAMPLE_SIZE, SAMPLE_SIZE).data;
      let rSum = 0;
      let gSum = 0;
      let n = 0;
      for (let i = 0; i < data.length; i += 4) {
        rSum += data[i];
        gSum += data[i + 1];
        n++;
      }
      if (n > 0) {
        const warmAvg = (rSum * 0.72 + gSum * 0.28) / (n * 255);
        // Video is intentionally dark/moody; boost average into useful flash.warmStrength range.
        targetWarm = Math.max(0.24, Math.min(0.88, 0.24 + warmAvg * 2.2));
      }
    } catch {
      targetWarm = BASE_WARM_STRENGTH;
    }
  }

  return {
    update(dt /* , t */) {
      if (ctx.started && !playSucceeded && !playAttempted) {
        tryPlay();
      }

      sampleTimer += dt;
      if (sampleTimer >= SAMPLE_INTERVAL) {
        sampleTimer = 0;
        sampleBrightness();
      }

      const k = Math.min(1, dt * 4.0);
      smoothWarm += (targetWarm - smoothWarm) * k;

      // Drive ctx.flash warm strength unless another module (e.g. NEON-002 sky) owns it.
      if (ctx.flash && !ctx.flashControlled) {
        ctx.flash.warmStrength = smoothWarm;
      }
    },
    dispose() {
      if (goBtn) goBtn.removeEventListener('click', onGesture);
      document.removeEventListener('pointerdown', onGesture);
      video.pause();
      video.removeAttribute('src');
      video.load();
      video.remove();
      texture.dispose();
      geometry.dispose();
      material.dispose();
      ctx.scene.remove(mesh);
    },
  };
}
