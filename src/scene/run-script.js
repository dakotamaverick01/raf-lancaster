// The 3 min 45 s run, as data (S4 animatic). Source: reference/script/SHOT-LIST.md (11 beats). The director
// (director.js) plays it. Times in seconds from "board". Edit timings here; nothing else needs to change.
// Lines start a beat BEFORE a cut when they belong to the next shot (J-cuts, owner's idea 1).

export const LENGTH = 225;

// Shots: view + camera moves. cam = [[t, yawOffset, pitchOffset], ...] relative to the seat (lanc-inside VIEWS),
// eased between keys. Positive yaw = look left. lift = the cookie lift (camera rises, beat 8).
export const SHOTS = [
  { at: 0,   view: 'cockpit', cam: [[0, 0, 0]] },                                    // 1 black: engines come up
  { at: 10,  view: 'aft',     cam: [[10, -0.05, -0.05], [21, 0.06, -0.02]] },        // 2a the navigator at his table
  { at: 21,  view: 'cockpit', cam: [[21, 0.05, 0.02], [45, -0.03, 0.04]] },          // 2 the glow ahead
  { at: 45,  view: 'rear',    cam: [[45, 0.1, 0.02]] },   // 3 tail-end Charlie: you swing the turret (no scripted sweep, 14 Dec)
  { at: 65,  view: 'cockpit', cam: [[65, -0.02, -0.04], [90, 0.02, -0.08]] },        // 4 markers going down
  { at: 90,  view: 'cockpit', cam: [[90, 0.10, 0.0], [96, 0.24, 0.05], [110, 0.18, -0.04]] }, // 5 somebody's coned (ahead-left)
  { at: 110, view: 'nose',    cam: [[110, 0, -0.04], [125, 0, -0.1]] },              // 6 bomb doors open
  { at: 125, view: 'nose',    cam: [[125, 0, -0.1], [155, 0.02, -0.16]] },          // 7 left, left... steady
  { at: 155, view: 'nose',    cam: [[155, 0.02, -0.16], [160, 0.0, -0.26]], lift: 155.4 }, // 8 bombs gone
  { at: 160, view: 'cockpit', cam: [[160, 0, -0.03], [176, 0.02, -0.05], [180, -0.25, -0.02]] }, // 9 hold her for the photo
  { at: 180, view: 'rear',    cam: [[180, 0, -0.16], [192, 0.05, -0.2], [215, 0.3, -0.3]] },  // the turret drifts round to the city       // 10 the city burns behind
];

// Black overlay: [time, opacity] keys (eased). Titles: [from, to, text, kind].
export const BLACK = [[0, 1], [8, 1], [10.5, 0], [207, 0], [215, 1], [LENGTH, 1]];
export const CARDS = [
  [2, 7.5, 'RAF Lancaster PB164\nOver Germany\nNovember 1944', 'title'],
  [216, 224, 'Bomber Command lost 55,573 aircrew.\nTheir average age was 22.', 'end'],
];

// Voices (ElevenLabs, 14 Dec): assets/voices/<id>.mp3. Cut from one long take by Claude by timing and voice
// likeness (not heard); lines with no file stay subtitles only. 9c and 9e cut (owner, 14 Dec); the last line reuses 2f.
export const VOICED = new Set(['2a', '2b', '2c', '2d', '2e', '2f', '3a', '3b', '3c', '3d', '4a', '4b', '4c', '5a', '5b',
  '5c', '5d', '5e', '6a', '6b', '6c', '7a', '7b', '7c', '7d', '8a', '9a', '9b', '9d', '9f', '10a', '10b']);

// Lines: [time, who, words, kind]. kind 'rt' = the Master Bomber on the radio, else intercom.
// id = the voice file name later: assets/voices/<beat><letter>.mp3 (voice sheet).
export const LINES = [
  [11.5, 'Nav', 'Nav to skipper. Eight minutes to target. Steer one-one-five.', 'intercom', '2a'],
  [17, 'Skipper', 'One-one-five. Thanks, Nav.', 'intercom', '2b'],
  [23, 'Engineer', 'She’s running sweet, skip. Fuel’s fine.', 'intercom', '2c'],
  [29, 'Skipper', 'Gunners, eyes open. They’ll be waiting for us on the way in.', 'intercom', '2d'],
  [34.5, 'Mid-upper', 'Mid-upper, OK.', 'intercom', '2e'],
  [36.5, 'Rear gunner', 'Rear gunner, OK.', 'intercom', '2f'],
  [43.5, 'Engineer', 'Starting Window, skip.', 'intercom', '3a'],
  [46, 'Skipper', 'OK.', 'intercom', '3b'],
  [50, 'Rear gunner', 'All quiet back here, skip. Bloody cold, though.', 'intercom', '3c'],
  [56, 'Skipper', 'Keep that turret moving.', 'intercom', '3d'],
  [63.5, 'Master Bomber', 'Hello Mainforce, Mainforce. Kingfisher here. Bomb the greens. Bomb the green markers. Reds are overshooting. Ignore the reds.', 'rt', '4a'],
  [76, 'Skipper', 'Hear that, bomb aimer? Greens.', 'intercom', '4b'],
  [79.5, 'Bomb aimer', 'Greens. Got it, skip.', 'intercom', '4c'],
  [91.5, 'Engineer', 'Christ. Somebody’s coned, skip. Ahead, port side.', 'intercom', '5a'],
  [96, 'Skipper', 'Don’t look at the lights, you’ll lose your night eyes.', 'intercom', '5b'],
  [100.5, 'Mid-upper', 'He’s hit... he’s going down. Come on, get out. Get out.', 'intercom', '5c'],
  [105.5, 'Mid-upper', 'One chute... two...', 'intercom', '5d'],
  [108.3, 'Nav', 'Nav. Logging it. Lancaster down over the target.', 'intercom', '5e'],
  [113.3, 'Bomb aimer', 'Bomb aimer to skipper. I’ve got the greens. Bomb doors open.', 'intercom', '6a'],
  [118, 'Skipper', 'Bomb doors open.', 'intercom', '6b'],
  [121, 'Bomb aimer', 'Selector switches on. Running up.', 'intercom', '6c'],
  [126, 'Bomb aimer', 'Left, left... steady. Left, left... steady.', 'intercom', '7a'],
  [132.5, 'Bomb aimer', 'Right... steady... steady.', 'intercom', '7b'],
  [140, 'Skipper', 'Come on. Come on.', 'intercom', '7c'],
  [145, 'Bomb aimer', 'Steady... steady... steady...', 'intercom', '7d'],
  [155.2, 'Bomb aimer', 'Bombs gone!', 'intercom', '8a'],
  [160.5, 'Bomb aimer', 'Hold her steady, skip. Camera’s running.', 'intercom', '9a'],
  [163.5, 'Skipper', 'Holding.', 'intercom', '9b'],
  [177.5, 'Skipper', 'Bomb doors closed.', 'intercom', '9d'],
  [180.5, 'Skipper', 'Right. Let’s go home.', 'intercom', '9f'],
  [190, 'Rear gunner', 'Rear gunner to skipper. You should see it back here, skip. The whole place is alight.', 'intercom', '10a'],
  [197, 'Skipper', 'Eyes on the sky, rear gunner. It’s not over yet.', 'intercom', '10b'],
  [203, 'Rear gunner', 'Rear gunner, OK.', 'intercom', '2f'],
];

// The approach: the aiming point is 12 km ahead at 0:10, ~1.5 km ahead as the bombs go (2:35: they fly on
// forward as they fall, and the nose only sees ahead-down), under us at ~2:56, at ~72 m/s.
export const TRAVEL = { from: 12000, t0: 10, tZero: 176 };
// Raid heat: [time, level 0..1] (eased). Quiet run-in, building as the markers go down.
export const LEVEL = [[0, 0.15], [55, 0.2], [66, 0.7], [90, 1], [LENGTH, 1]];
// The town swings away to our right as we turn for home after the photo (radians).
export const TURN = [[0, 0], [127, 0], [131, 0.04], [134, -0.1], [140, -0.12], [178, -0.12], [190, -0.57], [LENGTH, -0.62]];   // 7a-7b: the aimer's "left, left... right" corrections bring the greens onto the sight

// Cues: [time, what]. The director calls these on ctx.raid / ctx.sound.fx / ctx.drop if they exist yet.
// Look-around per seat (14 Dec, owner: "let us enjoy the parts of the plane we built"). How far a drag can turn
// from where the shot points, in radians: yaw left/right, pitch up/down. The rear turret gets its own swing later.
export const LOOK = {
  cockpit: { yaw: 2.6,  up: 0.6, down: 0.6 },   // 14 Dec: wider, to see the whole cabin back to the door
  aft:     { yaw: 2.6,  up: 0.6, down: 0.6 },
  nose:    { yaw: 1.2,  up: 0.9, down: 0.5 },
  rear:    { yaw: 1.4,  up: 0.6, down: 0.6 },
};
// Moments the camera takes your eye back to the shot, so the big beats are never missed: [from, to] seconds.
export const PULL = [[63.5, 66.5], [87, 90.5], [108.5, 111], [136.5, 138.5], [153, 156.5], [173.5, 176], [188, 191]];

export const CUES = [
  [44, 'fx.loop.wind.on'], [46, 'turretFx.window'], [65, 'fx.loop.wind.off'],
  [66, 'raid.markers.red'], [70, 'raid.markers.green'], [84, 'raid.markers.green'],
  [88, 'raid.cone'],
  [119.7, 'fx.doorsOpen'], [122, 'fx.loop.sight.on'],
  [137.5, 'raid.closeBurst.left'], [137.6, 'fx.rattle.left'],
  [155.3, 'fx.release'], [155.3, 'drop.release'], [156, 'fx.loop.sight.off'],
  [166, 'fx.photo'], [175, 'raid.photoflash'],
  [178, 'fx.doorsClose'],
  [180, 'fx.loop.wind.on'],
  [203, 'sound.fade.18.11'],   // the engines fade away under the closing black
];
