# Meshy aircrew -> w7_rig (stage 3). Not part of the site.
Claude's pipeline for the owner's two Meshy crewmen (`assets/men/crew/crew1|2.*`), adapted from Whiskey 7's
`tools/meshy/` (same scripts; chute removed, no normal bake: Meshy's own 2K normal map is kept).
Sources: the owner's Meshy exports (remesh, 44.6k tris, ~17 MB each, kept out of the repo).
crew1 = Irvin jacket + oxygen mask (pilot, engineer, bomb aimer, gunners); crew2 = battledress + Mae West (navigator, wireless op).

Needs bpy (`uv venv -p 3.13 /tmp/bpyenv && uv pip install bpy numpy scipy opencv-python-headless`) and
`@gltf-transform/cli`. Per man, work dir `W7_WORK` holds `rig_plain.glb` (`gltf-transform copy` of
Whiskey 7's `assets/men/rig/trooper_clean.glb`), `tex2k_0.png` (colour), `tex2k_1.png` (metal/rough), `m2_nrm.png` (normal).
1. `W7_PROTECT=0.82:9 W7_PF=0.6 python decimate.py -- src.glb 11000:m2_near.glb`, then without W7_PROTECT `3500:m2_far.glb`.
2. `W7_T=<arm joints> python fit_rig.py`: crew1 S .21,.955,-.055 E .376,.652,-.025 Wr .487,.45,.06;
   crew2 S .215,.955,-.06 E .33,.63,-.035 Wr .372,.41,.04 (his left arm, glTF metres after the man transform).
3. `W7_ARMR=<1.45 crew1 | 1.2 crew2> W7_INBOARD=<0.09 | 0.07> W7_BACK=0.12 python transfer2.py old_bind.npz m2_near.glb 0.974790 w_near.npz`
   (ARMR widens the arm region for bulky sleeves; INBOARD/BACK wide because gloves are big and there are no hip pouches:
   the Whiskey 7 values tore the Irvin gloves into flying flecks).
4. `python build_glb.py raw.glb`, then `gltf-transform webp --quality 85` + `draco --method edgebreaker`, rename textures to `crewN_*.webp`.
Result: near 10.9k tris, far 3.4k (old paratroopers 20k / 6.2k), ~1.6 MB per man.
Poses are not baked here: `src/scene/crew-pose.js` builds each station pose at load (IK hands to the yoke, table, radio).
