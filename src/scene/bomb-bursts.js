// Heavy flak bursts ported from Whiskey 7's flak-bursts.js, at 3x peak burst rate * ctx.load.
// 3 draw calls: billowing smoke (GLOW_LAYER half-res), flash/fireball/halo (full-res), sparks (full-res).
// Triggers onCloseBurst(x, y, z, strength) when a burst goes off within ~150 m.
import * as THREE from 'three';
import { GLOW_LAYER } from '../core/glow.js';

const { cos, exp, floor, hypot, max, min, pow, random, sin, PI } = Math;
const TAU = PI * 2;
const AIR = 48;
const PUFF_OFFSETS = [
  [0.00, 0.00, 0.00, 1.08, 0.92, 0],
  [0.54, 0.22, 0.20, 0.86, 0.72, 1],
  [-0.50, 0.26, -0.24, 0.84, 0.70, 2],
  [0.20, -0.44, 0.46, 0.80, 0.66, 3],
  [-0.32, -0.34, -0.48, 0.80, 0.64, 1],
];
const PUFFS = PUFF_OFFSETS.length;

const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
const lerp = (a, b, t) => a + (b - a) * t;
const rand = (a, b) => a + random() * (b - a);
const sstep = (a, b, x) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
const set4 = (a, i, x, y, z, w) => { i *= 4; a[i] = x; a[i + 1] = y; a[i + 2] = z; a[i + 3] = w; };
const h2 = (x, y) => { const n = sin(x * 127.1 + y * 311.7) * 43758.5453; return n - floor(n); };
const vn = (x, y) => {
  const ix = floor(x), iy = floor(y), fx = x - ix, fy = y - iy;
  const ux = fx * fx * (3 - 2 * fx), uy = fy * fy * (3 - 2 * fy);
  return lerp(lerp(h2(ix, iy), h2(ix + 1, iy), ux), lerp(h2(ix, iy + 1), h2(ix + 1, iy + 1), ux), uy);
};
const fbm = (x, y) => vn(x, y) * 0.56 + vn(x * 2.07 + 11.3, y * 2.07 + 7.1) * 0.29 + vn(x * 4.19 + 23.7, y * 4.19 + 19.4) * 0.15;

function makePuffAtlas() {
  const SIZE = 256, CELL = 128, data = new Uint8Array(SIZE * SIZE * 4);
  const seeds = [[3.1, 4.7, 2.3, 0.14, -0.06], [17.4, 9.2, 2.6, -0.12, 0.10], [29.8, 21.5, 2.5, 0.08, 0.14], [43.2, 13.8, 2.8, -0.10, -0.12]];
  for (let tile = 0; tile < 4; tile++) {
    const tx = (tile & 1) * CELL, ty = (tile >> 1) * CELL;
    const [sx, sy, freq, ox, oy] = seeds[tile];
    for (let y = 0; y < CELL; y++) {
      const v = ((y + 0.5) / CELL) * 2 - 1;
      for (let x = 0; x < CELL; x++) {
        const u = ((x + 0.5) / CELL) * 2 - 1, r = hypot(u, v);
        if (r >= 0.96) continue;
        const n1 = fbm(u * freq + sx, v * freq + sy);
        const edge = sstep(0.95, 0.60, r);
        const lobe = hypot(u - ox, v - oy) * 0.55 + r * 0.45;
        const smoke = sstep(0.90, 0.18, lobe + (n1 - 0.5) * 0.48) * edge * (0.76 + 0.24 * n1);
        const fire = clamp((pow(max(0, 1 - r * 1.05), 1.85) * 0.62 + exp(-r * r * 10) * 0.38) * (0.52 + 0.72 * n1), 0, 1) * edge;
        const idx = ((ty + y) * SIZE + (tx + x)) * 4;
        data[idx] = (fire * 255) | 0;
        data[idx + 1] = (smoke * 255) | 0;
        data[idx + 2] = (clamp(0.45 + 0.3 * (0.5 - v * 0.5) + (n1 - 0.45) * 0.4, 0, 1) * 255) | 0;
        data[idx + 3] = (clamp(n1 * 0.65 + (1 - r) * 0.35, 0, 1) * edge * 255) | 0;
      }
    }
  }
  const tex = new THREE.DataTexture(data, SIZE, SIZE, THREE.RGBAFormat);
  tex.minFilter = THREE.LinearMipmapLinearFilter;
  tex.magFilter = THREE.LinearFilter;
  tex.generateMipmaps = true;
  tex.needsUpdate = true;
  return tex;
}

const SMOKE_VS = /* glsl */ `attribute vec4 aP,aS,aE;varying vec2 vU,vL;varying vec4 vS,vE;varying float vD;
void main(){vL=uv;float ti=floor(aE.x+0.5);vU=vec2(mod(ti,2.0),floor(ti*0.5))*0.5+uv*0.5;vS=aS;vE=aE;
float c=cos(aS.x),s=sin(aS.x);vec4 m=modelViewMatrix*vec4(aP.xyz,1.0);vD=length(m.xyz);
m.xy+=vec2(position.x*c-position.y*s,position.x*s+position.y*c)*aP.w;gl_Position=projectionMatrix*m;}`;

const SMOKE_FS = /* glsl */ `uniform sampler2D uT;varying vec2 vU,vL;varying vec4 vS,vE;varying float vD;
void main(){vec4 t=texture2D(uT,vU);float rad=length(vL-0.5)*2.0;float safe=smoothstep(0.98,0.78,rad);
float erode=smoothstep(vE.y,vE.y+0.42,t.g*0.78+t.a*0.32);
float a=t.g*erode*safe*vS.y*smoothstep(900.0,620.0,vD)*smoothstep(10.0,22.0,vD);if(a<0.005)discard;
vec3 soot=mix(vec3(0.012,0.012,0.014),vec3(0.045,0.042,0.044),t.b)*vS.w;
vec3 fCol=mix(vec3(3.6,1.05,0.12),vec3(1.25,0.14,0.02),vE.z);
gl_FragColor=vec4(soot+fCol*(vS.z*t.r*(0.45+0.95*t.r)),a);}`;

const FLASH_VS = /* glsl */ `attribute vec4 aP,aC,aQ;varying vec2 vU,vL;varying vec4 vC;varying float vM,vD;
void main(){vL=uv;float ti=floor(aQ.y+0.5);vU=vec2(mod(ti,2.0),floor(ti*0.5))*0.5+uv*0.5;vC=aC;vM=aQ.z;
float c=cos(aQ.x),s=sin(aQ.x);vec4 m=modelViewMatrix*vec4(aP.xyz,1.0);vD=length(m.xyz);
m.xy+=vec2(position.x*c-position.y*s,position.x*s+position.y*c)*aP.w;gl_Position=projectionMatrix*m;}`;

const FLASH_FS = /* glsl */ `uniform sampler2D uT;varying vec2 vU,vL;varying vec4 vC;varying float vM,vD;
void main(){vec2 d=(vL-0.5)*2.0;float r2=dot(d,d);if(r2>=1.0)discard;float r=sqrt(r2);
float sk=smoothstep(920.0,640.0,vD)*smoothstep(6.0,14.0,vD);vec4 t=texture2D(uT,vU);float mask;
if(vM<0.5){mask=(exp(-r2*14.0)*0.75+pow(1.0-r,2.8)*0.45)*(0.82+0.28*t.r);}
else if(vM<1.5){mask=t.r*smoothstep(0.96,0.28,r)*(0.55+0.75*t.g);}
else{float s=1.0-r2;mask=s*s*s*0.65;}
vec3 col=vC.rgb*(vC.a*mask*sk);if(col.r+col.g+col.b<0.002)discard;gl_FragColor=vec4(col,1.0);}`;

const SPARK_VS = /* glsl */ `attribute vec4 aP,aV,aC;varying vec2 vU;varying vec4 vC;varying float vD;
void main(){vU=uv;vC=aC;vec4 m=modelViewMatrix*vec4(aP.xyz,1.0);vD=length(m.xyz);
vec3 v=(modelViewMatrix*vec4(aV.xyz,0.0)).xyz;float l=length(v.xy);
vec2 aL=l>0.001?v.xy/l:vec2(0.0,1.0),aW=vec2(aL.y,-aL.x);
float w=aP.w,h=max(w*1.4,aV.w*clamp(l/(length(v)+0.001),0.22,1.0));
m.xy+=aW*(position.x*w)+aL*(position.y*h);gl_Position=projectionMatrix*m;}`;

const SPARK_FS = /* glsl */ `varying vec2 vU;varying vec4 vC;varying float vD;
void main(){float dx=(vU.x-0.5)*2.0,along=vU.y;
float tip=smoothstep(0.35,0.92,along)*smoothstep(1.0,0.86,along);
float tail=pow(clamp(along,0.0,1.0),1.7)*smoothstep(1.0,0.84,along);
float core=exp(-dx*dx*18.0)*(0.35*tail+0.95*tip)*smoothstep(860.0,620.0,vD);
vec3 col=mix(vC.rgb,vec3(5.5,3.8,1.4),tip*0.55)*(vC.a*core);
if(col.r+col.g+col.b<0.002)discard;gl_FragColor=vec4(col,1.0);}`;

function makeLayer(attrs, maxN, vs, fs, uniforms, order, additive, layer) {
  const g = new THREE.InstancedBufferGeometry();
  g.setIndex([0, 1, 2, 0, 2, 3]);
  g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5, 0, -0.5, 0.5, 0]), 3));
  g.setAttribute('uv', new THREE.BufferAttribute(new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), 2));
  const a = {};
  for (const k of attrs) {
    const at = new THREE.InstancedBufferAttribute(new Float32Array(maxN * 4), 4);
    at.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute(k, at);
    a[k] = at;
  }
  g.instanceCount = 0;
  const mat = new THREE.ShaderMaterial({
    uniforms, vertexShader: vs, fragmentShader: fs, transparent: true,
    blending: additive ? THREE.AdditiveBlending : THREE.NormalBlending,
    side: THREE.FrontSide, depthWrite: false, depthTest: true, fog: false,
  });
  const mesh = new THREE.Mesh(g, mat);
  mesh.frustumCulled = false;
  mesh.renderOrder = order;
  if (layer !== undefined) mesh.layers.set(layer);
  return { mesh, geo: g, mat, a };
}

export function createBursts(root, load, onCloseBurst, ctx) {
  const maxB = Math.max(20, Math.round(64 * load));
  const maxP = maxB * PUFFS;
  const maxF = maxB * 3;
  const maxSp = maxB * 10;

  const uT = { uT: { value: makePuffAtlas() } };
  const smoke = makeLayer(['aP', 'aS', 'aE'], maxP, SMOKE_VS, SMOKE_FS, uT, -2, false, GLOW_LAYER);
  const flash = makeLayer(['aP', 'aC', 'aQ'], maxF, FLASH_VS, FLASH_FS, uT, -1, true, 0);
  const spark = makeLayer(['aP', 'aV', 'aC'], maxSp, SPARK_VS, SPARK_FS, {}, -1, true, 0);
  smoke.mesh.name = 'flakSmoke';
  flash.mesh.name = 'flakFlashes';
  spark.mesh.name = 'flakSparks';
  root.add(smoke.mesh, flash.mesh, spark.mesh);

  const bursts = Array.from({ length: maxB }, () => ({ on: 0, a: 0, l: 4, x: 0, y: 0, z: 0, s: 1, r: 12, r0: 0, yw: 0, tile: 0, far: 0 }));
  const sparks = Array.from({ length: maxSp }, () => ({ on: 0, a: 0, l: 0.7, x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, w: 0.5, ln: 3, s: 1 }));
  let spIdx = 0;
  let nextB = 0.08;
  const flush = (l, n) => { l.geo.instanceCount = n; if (n > 0) for (const k in l.a) l.a[k].needsUpdate = true; };

  const raidRate = () => {
    const rd = ctx?.raid;
    if (!rd) return 1;
    if (rd.level <= 0.01) return 0;
    return rd.level * (0.06 + 0.94 * (1 - sstep(2500, 10500, Math.abs(rd.travel))));
  };

  function spawnSparks(x, y, z, s, dist) {
    if (dist > 480) return;
    const count = dist < 160 ? 10 : 6;
    const sc = clamp(dist / 120, 0.7, 1.9);
    for (let i = 0; i < count; i++) {
      const sp = sparks[spIdx]; spIdx = (spIdx + 1) % maxSp;
      const th = rand(0, TAU), ph = rand(-0.7, 0.8), cp = cos(ph);
      const spd = rand(38, 105) * (0.75 + s * 0.35);
      sp.on = 1; sp.a = 0; sp.l = rand(0.35, 0.85);
      sp.x = x; sp.y = y; sp.z = z;
      sp.vx = cos(th) * cp * spd; sp.vy = sin(ph) * spd + rand(2, 14); sp.vz = sin(th) * cp * spd;
      sp.w = rand(0.7, 1.25) * sc; sp.ln = rand(4.5, 9.5) * sc; sp.s = rand(1.1, 1.8) * s;
    }
  }

  function spawnAt(wx, wy, wz, s, far) {
    let b = bursts[0], old = -1;
    for (const c of bursts) { if (!c.on) { b = c; break; } if (c.a > old) { old = c.a; b = c; } }
    const dist = hypot(wx, wy, wz);
    const rd = ctx?.raid, tr = rd ? rd.travel : 0, tn = rd ? rd.turn : 0, ct = cos(tn), st = sin(tn);
    const lx = wx * ct + wz * st, lz = -wx * st + wz * ct + tr;
    b.on = 1; b.a = 0; b.l = far ? rand(2.2, 3.6) : rand(3.2, 5.2);
    b.x = lx; b.y = wy; b.z = lz; b.s = s; b.far = far ? 1 : 0;
    b.r = far ? rand(7, 13) : lerp(10, 22, clamp((s - 0.5) / 1.1, 0, 1)) * rand(0.85, 1.18);
    b.r0 = rand(0, TAU); b.yw = rand(0, TAU); b.tile = floor(random() * 4);
    spawnSparks(lx, wy, lz, s, dist);
    if (dist < 165 && onCloseBurst) onCloseBurst(wx, wy, wz, s, dist);
  }

  function spawn(isCloseForced = false) {
    const rd = ctx?.raid;
    const farOnly = !isCloseForced && rd?.scripted && (rd.level < 0.35 || Math.abs(rd.travel) > 6000);
    const isClose = isCloseForced || (!farOnly && random() < 0.24);
    const s = isClose ? rand(1.0, 1.55) : rand(0.55, 1.2);
    const far = farOnly || (!isClose && random() < 0.32);
    const behind = random() < 0.26;
    let wx, wy, wz;
    if (isClose) {
      wx = (random() < 0.5 ? -1 : 1) * rand(28, 118); wy = rand(-34, 48); wz = behind ? rand(35, 130) : -rand(42, 135);
    } else if (far) {
      wx = (random() < 0.5 ? -1 : 1) * rand(120, 460); wy = rand(-180, 160); wz = behind ? rand(160, 520) : -rand(220, 640);
    } else {
      wx = (random() < 0.5 ? -1 : 1) * rand(45, 290); wy = rand(-110, 115); wz = behind ? rand(75, 340) : -rand(85, 390);
    }
    spawnAt(wx, wy, wz, s, far);
  }

  if (ctx?.raid?._hooks) {
    ctx.raid._hooks.closeBurst = (side) => {
      const wx = side === 'right' ? 52 : side === 'below' ? 6 : -52;
      const wy = side === 'below' ? -52 : 6;
      spawnAt(wx, wy, -28, 1.55, false);
    };
  }

  const initCount = Math.min(maxB, Math.round(18 * load * raidRate()));
  for (let i = 0; i < initCount; i++) {
    spawn(false);
    bursts[i].a = rand(0.02, 2.2);
  }
  let coneFlakCd = 0.4;

  function update(dt) {
    const rate = raidRate();
    if (rate > 0.005 && (nextB -= dt * rate) <= 0) {
      spawn(false);
      nextB = (random() < 0.42 ? rand(0.05, 0.14) : rand(0.16, 0.42)) / Math.max(0.4, load);
    }
    const cn = ctx?.raid?._cone, cb = ctx?.conedBomber;
    if (cn?.active && cb) {
      if (cn.hitPending && cn.t >= 12.0) {
        cn.hitPending = false;
        spawnAt(cb.x + 6, cb.y + 2, cb.z + 4, 1.65, false);
      } else if (cn.t >= 3.5 && cn.t <= 14.5 && (coneFlakCd -= dt) <= 0) {
        coneFlakCd = rand(0.42, 0.78);
        spawnAt(cb.x + rand(-34, 34), cb.y + rand(-18, 22), cb.z + rand(-24, 24), rand(0.95, 1.35), false);
      }
    }

    const sP = smoke.a.aP.array, sS = smoke.a.aS.array, sE = smoke.a.aE.array;
    const fP = flash.a.aP.array, fC = flash.a.aC.array, fQ = flash.a.aQ.array;
    const tr = ctx?.raid ? ctx.raid.travel : 0;
    let sN = 0, fN = 0;

    for (let i = 0; i < maxB; i++) {
      const b = bursts[i];
      if (!b.on) continue;
      if ((b.a += dt) >= b.l || hypot(b.x, b.y, (b.z += AIR * dt) - tr) > 840) { b.on = 0; continue; }
      const { x, y, z, r, a, l } = b, u = a / l;
      const cl = sstep(160, 40, hypot(x, y, z - tr));

      if (a < 0.78) {
        const atk = sstep(0, 0.015, a), pw = (0.95 + b.s * 0.75) * (1 + cl * 0.9);
        const coreI = atk * exp(-a * 20.0);
        if (coreI > 0.01 && fN < maxF) {
          set4(fP, fN, x, y, z, r * (1.2 + a * 5.2));
          set4(fC, fN, 9.2, 6.2, 2.4, coreI * pw); set4(fQ, fN++, b.r0, b.tile, 0, 0);
        }
        const fbI = atk * exp(-a * 5.8);
        if (fbI > 0.012 && fN < maxF) {
          const cool = clamp(a / 0.55, 0, 1);
          set4(fP, fN, x, y, z, r * (1.25 + sstep(0, 0.42, a) * 1.4));
          set4(fC, fN, lerp(5.4, 1.35, cool), lerp(2.8, 0.16, pow(cool, 0.65)), lerp(0.9, 0.02, pow(cool, 0.45)), fbI * pw * 0.92);
          set4(fQ, fN++, b.r0 + 1.4 + a * 0.55, (b.tile + 1) & 3, 1, 0);
        }
        const haloI = atk * exp(-a * 9.0);
        if (!b.far && haloI > 0.01 && fN < maxF) {
          set4(fP, fN, x, y, z, min(r * (2.5 + cl * 1.2 + a * 6.0), 68));
          set4(fC, fN, 2.4, 0.88, 0.22, haloI * pw * 0.50); set4(fQ, fN++, 0, b.tile, 2, 0);
        }
      }

      const smA = sstep(0.03, 0.18, a) * (1 - sstep(0.55, 1.0, u)) * 0.62;
      if (smA > 0.008) {
        const grow = (0.4 + 0.6 * sstep(0, 0.36, a)) * (1 + u * 0.72);
        const hot = exp(-a * 5.0) * (0.85 + b.s * 0.55), cool = clamp(a / 0.62, 0, 1);
        const erosion = sstep(0.45, 1.0, u) * 0.62, dr = r * (grow * 0.46 + a * 0.06);
        const cy = cos(b.yw), sy = sin(b.yw), count = b.far ? 2 : PUFFS;
        for (let j = 0; j < count && sN < maxP; j++) {
          const [rx, ry, rz, szM, alM, tOff] = PUFF_OFFSETS[j];
          set4(sP, sN, x + (rx * cy - rz * sy) * dr, y + ry * dr + a * 0.9, z + (rx * sy + rz * cy) * dr, min(r * szM * grow * 1.22, 42));
          set4(sS, sN, b.r0 + j * 1.25, smA * alM, j ? hot * 0.58 : hot, 0.88 + j * 0.04);
          set4(sE, sN++, (b.tile + tOff) & 3, erosion, cool, 0);
        }
      }
    }

    const kP = spark.a.aP.array, kV = spark.a.aV.array, kC = spark.a.aC.array;
    const spDrag = exp(-2.4 * dt);
    let kN = 0;
    for (let i = 0; i < maxSp; i++) {
      const sp = sparks[i];
      if (!sp.on) continue;
      if ((sp.a += dt) >= sp.l) { sp.on = 0; continue; }
      sp.vx *= spDrag; sp.vy = sp.vy * spDrag - 22.0 * dt; sp.vz *= spDrag;
      sp.x += sp.vx * dt; sp.y += sp.vy * dt; sp.z += (sp.vz + AIR) * dt;
      const u = sp.a / sp.l, inten = (1 - u * u) * sp.s;
      if (inten < 0.02 || kN >= maxSp) continue;
      set4(kP, kN, sp.x, sp.y, sp.z, sp.w * (1 - u * 0.35));
      set4(kV, kN, sp.vx, sp.vy, sp.vz + AIR * 0.7, sp.ln * (1 - u * 0.45));
      set4(kC, kN++, lerp(5.2, 2.2, u), lerp(2.8, 0.35, pow(u, 0.7)), lerp(0.85, 0.04, pow(u, 0.45)), inten);
    }

    flush(smoke, sN); flush(flash, fN); flush(spark, kN);
  }

  return { update };
}
