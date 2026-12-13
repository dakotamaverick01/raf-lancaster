// How you move. Phone: left thumb = floating joystick (walk), right thumb = drag to look.
// Desktop: WASD / arrow keys to walk, mouse drag to look.
// `bounds` = { minX, maxX, minZ, maxZ } in metres: the walkable floor area.
// `start` = { x, z, yaw } (optional): where you stand and which way you face at the beginning.

const WALK_SPEED = 1.1;      // metres per second (a careful shuffle in a moving plane)
const LOOK_SPEED = 0.005;    // radians per pixel dragged
const JOY_RADIUS = 45;       // pixels of thumb travel for full speed
const PITCH_LIMIT = 1.3;     // about 75 degrees up or down

export function createControls(ctx, bounds, start = {}) {
  const { camera, renderer } = ctx;
  const el = renderer.domElement;
  const base = document.getElementById('joy-base');
  const knob = document.getElementById('joy-knob');

  let yaw = start.yaw ?? 0, pitch = start.pitch ?? 0;
  if (start.x !== undefined) camera.position.x = start.x;
  if (start.z !== undefined) camera.position.z = start.z;
  const move = { x: 0, y: 0 };          // joystick vector, -1..1
  let joyId = null, joyX = 0, joyY = 0;
  let lookId = null, lookX = 0, lookY = 0;
  const keys = new Set();

  el.addEventListener('pointerdown', (e) => {
    const leftSide = e.clientX < window.innerWidth * 0.45 && e.pointerType === 'touch';
    if (leftSide && joyId === null) {
      joyId = e.pointerId; joyX = e.clientX; joyY = e.clientY;
      base.style.left = joyX + 'px'; base.style.top = joyY + 'px'; base.style.display = 'block';
      knob.style.transform = '';
    } else if (lookId === null) {
      lookId = e.pointerId; lookX = e.clientX; lookY = e.clientY;
    }
    el.setPointerCapture(e.pointerId);
  });

  el.addEventListener('pointermove', (e) => {
    if (e.pointerId === joyId) {
      let dx = e.clientX - joyX, dy = e.clientY - joyY;
      const len = Math.hypot(dx, dy);
      if (len > JOY_RADIUS) { dx *= JOY_RADIUS / len; dy *= JOY_RADIUS / len; }
      knob.style.transform = `translate(${dx}px, ${dy}px)`;
      move.x = dx / JOY_RADIUS; move.y = -dy / JOY_RADIUS;
    } else if (e.pointerId === lookId) {
      yaw -= (e.clientX - lookX) * LOOK_SPEED;
      pitch -= (e.clientY - lookY) * LOOK_SPEED;
      pitch = Math.max(-PITCH_LIMIT, Math.min(PITCH_LIMIT, pitch));
      lookX = e.clientX; lookY = e.clientY;
    }
  });

  const release = (e) => {
    if (e.pointerId === joyId) { joyId = null; move.x = move.y = 0; base.style.display = 'none'; }
    if (e.pointerId === lookId) lookId = null;
  };
  el.addEventListener('pointerup', release);
  el.addEventListener('pointercancel', release);

  window.addEventListener('keydown', (e) => keys.add(e.key.toLowerCase()));
  window.addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));

  return {
    update(dt) {
      let mx = move.x, my = move.y;
      if (keys.has('w') || keys.has('arrowup')) my = 1;
      if (keys.has('s') || keys.has('arrowdown')) my = -1;
      if (keys.has('a') || keys.has('arrowleft')) mx = -1;
      if (keys.has('d') || keys.has('arrowright')) mx = 1;

      // Walk relative to where you're facing, on the floor plane only.
      const sin = Math.sin(yaw), cos = Math.cos(yaw);
      const p = camera.position;
      p.x += (mx * cos - my * sin) * WALK_SPEED * dt;
      p.z += (-mx * sin - my * cos) * WALK_SPEED * dt;
      p.x = Math.max(bounds.minX, Math.min(bounds.maxX, p.x));
      p.z = Math.max(bounds.minZ, Math.min(bounds.maxZ, p.z));

      camera.rotation.set(pitch, yaw, 0);
    },
  };
}
