// Worn-metal detail for the baked Blender cockpit (Claude, 13 Dec; owner: textures to match the Meshy props).
// cockpit.glb has one UV set (the bake atlas), so wear is projected from three sides ("triplanar") in the
// model's own space, reusing the fuselage's PaintedMetal014 textures (no new downloads). The bake keeps the
// shadows; this adds paint grain, a dent/scratch normal, and bare-metal chips that are shinier than the paint.
// Cost: 6 extra texture reads per pixel on cockpit walls only.
import * as THREE from 'three';

const VERT_DECL = 'varying vec3 vWearPos;\nvarying vec3 vWearN;\n';
const VERT_BODY = 'vWearPos = position; vWearN = normal;\n';

const FRAG_DECL = `
varying vec3 vWearPos;
varying vec3 vWearN;
uniform sampler2D uWearCol;
uniform sampler2D uWearNrm;
uniform float uWearScale;
uniform float uWearChip;
uniform float uWearBump;
uniform mat3 normalMatrix;
uniform vec3 uWearRepaint;
uniform float uWearFill;
float wearRp = 1.0;
vec3 wearW;
vec3 wearP;
float wearC;
float wearChip;
`;

// After map_fragment: paint grain + chips (bare aluminium shows through the black paint).
const FRAG_COLOR = `
{
#ifdef WEAR_REPAINT
  // RAF interior green below the sills, aft of the panel, ahead of the curtain; pedestal stays black.
  float rp = step(vWearPos.y, 1.07) * step(-3.30, vWearPos.z) * step(vWearPos.z, -1.32)
           * (1.0 - step(abs(vWearPos.x + 0.02), 0.16) * step(vWearPos.z, -2.6));
  float rpAO = clamp(0.55 + dot(diffuseColor.rgb, vec3(4.0)), 0.55, 1.2);
  diffuseColor.rgb = mix(diffuseColor.rgb, uWearRepaint * rpAO, rp);
  wearRp = rp;
#endif
  wearW = pow(abs(normalize(vWearN)), vec3(4.0));
  wearW /= (wearW.x + wearW.y + wearW.z);
  wearP = vWearPos * uWearScale;
  wearC = texture2D(uWearCol, wearP.zy).r * wearW.x + texture2D(uWearCol, wearP.xz).r * wearW.y
        + texture2D(uWearCol, wearP.xy).r * wearW.z;
  wearChip = smoothstep(0.075, 0.035, wearC) * uWearChip;
  diffuseColor.rgb *= mix(1.0, clamp(wearC / 0.165, 0.55, 1.45), 0.6);
  float bakeL = dot(diffuseColor.rgb, vec3(0.333));
  diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.30, 0.31, 0.32) * (0.35 + bakeL * 2.2), wearChip);
}
`;

const FRAG_ROUGH = `
roughnessFactor = mix(roughnessFactor, 0.28, wearChip);
`;
const FRAG_METAL = `
metalnessFactor = mix(metalnessFactor, 0.9, wearChip);
`;

// Night fill: painted surfaces stay faintly readable in the dark (moon through the canopy, scattered glow).
const FRAG_FILL = `
totalEmissiveRadiance += diffuseColor.rgb * uWearFill * wearRp;
`;

// After normal_fragment_maps: dents and scratches from the tiling normal map, projected the same way.
const FRAG_NORMAL = `
{
  vec3 nX = texture2D(uWearNrm, wearP.zy).xyz * 2.0 - 1.0;
  vec3 nY = texture2D(uWearNrm, wearP.xz).xyz * 2.0 - 1.0;
  vec3 nZ = texture2D(uWearNrm, wearP.xy).xyz * 2.0 - 1.0;
  vec3 pert = vec3(0.0, nX.y, nX.x) * wearW.x + vec3(nY.x, 0.0, nY.y) * wearW.y + vec3(nZ.x, nZ.y, 0.0) * wearW.z;
  normal = normalize(normal + normalMatrix * pert * uWearBump);
}
`;

// Call BEFORE attachFlashShader (it chains onto this). colTex/nrmTex: any tiling textures (RepeatWrapping).
export function attachWear(material, colTex, nrmTex, opts = {}) {
  if (!colTex) return material;
  const uniforms = {
    uWearCol: { value: colTex },
    uWearNrm: { value: nrmTex || colTex },
    uWearScale: { value: opts.scale ?? 3.0 },
    uWearChip: { value: opts.chip ?? 0.45 },
    uWearBump: { value: nrmTex ? (opts.bump ?? 0.7) : 0 },
    uWearFill: { value: opts.fill ?? 0 },
    uWearRepaint: { value: new THREE.Color(opts.repaint ?? 0) },
  };
  material.userData.wear = uniforms;   // night.js rescales uWearFill at a cut
  if (opts.repaint != null) material.defines = { ...(material.defines || {}), WEAR_REPAINT: '' };
  const prev = material.onBeforeCompile;
  material.onBeforeCompile = (shader, renderer) => {
    if (prev) prev.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = VERT_DECL + shader.vertexShader
      .replace('#include <begin_vertex>', '#include <begin_vertex>\n' + VERT_BODY);
    shader.fragmentShader = FRAG_DECL + shader.fragmentShader
      .replace('#include <map_fragment>', '#include <map_fragment>\n' + FRAG_COLOR)
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + FRAG_ROUGH)
      .replace('#include <metalnessmap_fragment>', '#include <metalnessmap_fragment>\n' + FRAG_METAL)
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n' + FRAG_FILL)
      .replace('#include <normal_fragment_maps>', '#include <normal_fragment_maps>\n' + FRAG_NORMAL);
  };
  const prevKey = material.customProgramCacheKey;
  material.customProgramCacheKey = () => (prevKey ? prevKey.call(material) : '') + (opts.repaint != null ? '|wearR' : '|wear');
  return material;
}
