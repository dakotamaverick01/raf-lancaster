# NEON-006c — Rear turret: go-ahead for push 2, with fixes (same branch, same chat)

**Branch:** `neon/006-rear-turret` · Follow `AGENTS.md` and `NEON-006` (pull `main` first).

Claude's review of mock-up 2: night lighting, guns placement and cost (2 draws, 9.3k triangles, 0.9 MB) are right.
The rest is judged **in the game**, where the sky, city, searchlights and frost shader are the real ones and the
render noise disappears. Do push 2 (part 4 of `NEON-006`) with these geometry fixes:

1. **Round, not boxy.** The FN20 is a rounded perspex cupola. The upright frames are still heavy posts: make every
   frame strip ≤ 2.5 cm wide and follow the curve of the cupola. No flat rectangular box shapes around the view.
2. **No slabs near the eye.** The two big dark boxes at the bottom-left and bottom-right corners of `mock-rear-2.jpg`
   hide the gun receivers. Shrink or move them so each pair of Brownings reads clearly: receivers, cocking
   handles and the brass belts feeding in.
3. **The open cut-out, clearly.** Straight ahead and a little above the sight: a hole about 30 × 40 cm with **no
   perspex**, a thin metal edge and frost crusted round its rim. Right now it reads as just another frame.
4. **Tail fin.** In `mock-rear-side-2.jpg` it is a flat orange disc. Make it the Lancaster's oval fin with a
   separate rudder (hinge line, trim tab), dark matt camouflage, thickness ~15 cm, lit only by glow from below.
5. Re-aim `VIEWS.rear` for the 50° lens if needed; tell Claude the numbers (Claude changes `lanc-inside.js`).

Budget, screenshots and done-when as in `NEON-006`. One line "Pushed …".
