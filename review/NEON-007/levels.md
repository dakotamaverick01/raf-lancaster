# NEON-007 — Audio Levels, Spectrum Peaks & Node Counts

Measured in headless Chrome (44.1 kHz `AudioContext`) with an `AnalyserNode` (`fftSize = 4096`, `smoothingTimeConstant = 0.5`) tapped onto `ctx.sound.output` (`DynamicsCompressorNode` limiter) after clicking **Tap to board** (`#go`) and letting the 1.1 s fade-in and per-seat ramps settle.
*Note: headless Chrome has no audible output — subjective sound quality is marked `?` for the owner's iPhone test.*

## Per-seat output level & top 3 frequency peaks

| Seat (`ctx.view`) | Output RMS (dBFS) | Peak 1 (Hz / dB) | Peak 2 (Hz / dB) | Peak 3 (Hz / dB) | Acoustic character |
| --- | ---: | --- | --- | --- | --- |
| `cockpit` | **−19.6 dBFS** | 269.2 Hz (−36.9 dB) | 129.2 Hz (−41.2 dB) | 333.8 Hz (−41.3 dB) | Strongest mechanical V12 firing peak (~265 Hz) & upper harmonics |
| `nose` | **−19.7 dBFS** | 269.2 Hz (−34.5 dB) | 129.2 Hz (−40.1 dB) | 64.6 Hz (−41.3 dB) | Muffled top end (LP 350 Hz), deeper closer 64.6 Hz engine rumble |
| `aft` | **−20.5 dBFS** | 269.2 Hz (−34.2 dB) | 129.2 Hz (−38.5 dB) | 333.8 Hz (−43.4 dB) | Mid-fuselage enclosure, slightly lower overall level |
| `rear` | **−18.1 dBFS** | 269.2 Hz (−37.8 dB) | 333.8 Hz (−43.0 dB) | 129.2 Hz (−43.5 dB) | Thinner engines (HP 140 Hz, peaks −3 to −6 dB), loudest broadband slipstream wind (LP 2200 Hz) |

- **Intercom duck check (`ctx.sound.duck(6, 0.5)` from `cockpit`):** output dropped cleanly from **−19.6 dBFS** to **−22.5 dBFS** (engine bus ducked −6 dB while airframe/wind remain), then recovered cleanly.
- **Merlin frequency band:** all primary engine peaks sit squarely in **80–400 Hz** (129.2, 269.2, 333.8 Hz) plus the 64.6 Hz quarter-order prop pass, so the iPhone speaker carries them.

## Audio node counts

| Moment | Bed nodes | Flak nodes | Total running nodes | Overlapping one-shots | Budget |
| --- | ---: | ---: | ---: | ---: | --- |
| At rest (after board) | 25 | 5 (persistent rattle + shrapnel) | **30** | **0** | ≤ 40 nodes, ≤ 12 one-shots |
| Busiest flak moment (4 rapid close bursts) | 25 | 13 (5 persistent + 2 × 4-node bursts) | **38** | **2** | ≤ 40 nodes, ≤ 12 one-shots |
| Post-burst (after 1 s) | 25 | 5 | **30** | **0** | Zero node leaks |

## On-screen readout (844×390, cockpit, `load 1`)

- **With sound (`/?debug`, `cockpit-sound-on.jpg`):**
  `fps 10  worst 10 | draws 45  tris 352.3k · pr 1 · g1 · sh · load 1 · cockpit`
  - Top-right `"Sound on"` button visible (89×44 px), zero overlap with bottom-left `"Copy results"` button.
  - 0 JS/WebGL page errors.
- **Without sound (`/?nosound`, `cockpit-nosound.jpg`):**
  `fps 14  worst 10 | draws 45  tris 352.3k · pr 1 · g1 · sh · load 1 · cockpit`
  - `ctx.sound` absent, 0 audio nodes, no `"Sound on"` button, 0 JS/WebGL page errors.
