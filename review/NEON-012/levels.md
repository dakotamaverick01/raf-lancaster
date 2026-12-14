# NEON-012 Audio Levels & Spectral Peaks

Measured in headless Chrome (`44.1 kHz`) with an `AnalyserNode` (`fftSize = 4096`, `smoothingTimeConstant = 0.2`) tapped directly on `ctx.sound.fx.outputNode` (before the master limiter), isolating each sound.

## Per-sound levels and top 3 frequency peaks

| Sound | Type | Peak (linear) | Peak (dBFS) | Top 3 frequency peaks (Hz / dB) | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `doorsOpen` | one-shot (+ roar loop) | 0.512 | -5.8 dB | 161 Hz (-28.4), 431 Hz (-32.2), 969 Hz (-37.4) | Hydraulic whine + latch/stop clunk; ramps roar loop up |
| `doors` (roar loop) | sustained loop | 0.240 | -12.4 dB | 581 Hz (-44.3), 258 Hz (-46.3), 700 Hz (-47.5) | Stays up after `doorsOpen`; modulated <= 10 Hz |
| `doorsClose` | one-shot (fades roar) | 0.528 | -5.5 dB | 183 Hz (-28.9), 409 Hz (-32.5), 786 Hz (-37.1) | Hydraulic whine + latch clunk; fades roar loop out over 2.0 s |
| `release` | one-shot | 0.460 | -6.7 dB | 161 Hz (-26.0), 409 Hz (-37.7), 614 Hz (-42.5) | Heavy clunk-clunk + stressed-aluminum airframe groan/creak |
| `rattle` | one-shot (panned) | 0.339 | -9.4 dB | 1098 Hz (-40.8), 915 Hz (-41.2), 2250 Hz (-41.5) | 22 scattered tin-roof shrapnel pings (~0.86 s, StereoPanner) |
| `photo` | one-shot | 0.183 | -14.8 dB | 560 Hz (-41.0), 1120 Hz (-45.0), 452 Hz (-45.3) | Quiet F24 shutter click-clack + film-advance whirr |
| `sight` | loop (`on`/`off`) | 0.099 | -20.1 dB | 538 Hz (-44.2), 355 Hz (-44.6), 183 Hz (-49.0) | Faint electrical hum (180 Hz PeriodicWave + harmonics) |
| `wind` | loop (`on`/`off`) | 0.252 | -12.0 dB | 1593 Hz (-46.6), 581 Hz (-46.7), 1960 Hz (-47.6) | Cut-out panel howl + rush, adds to rear seat's existing wind |

All top-3 frequency peaks across all seven sounds sit above **160 Hz** (well above the ~120 Hz iPhone speaker roll-off).

## Audio node counts

| State | `sound-fx` nodes | `sound-bed` nodes | `sound-flak` nodes | Notes |
| --- | ---: | ---: | ---: | --- |
| At rest (idle, after first tap) | **11** | 25 | 5 | Budget: <= 25 extra idle nodes |
| `doorsOpen` + `wind` + `sight` (during 1.65 s one-shot) | **14** | 25 | 5 | 11 persistent + 3 transient one-shot nodes |
| `doorsOpen` (roar sustained) + `wind` + `sight` all on | **11** | 25 | 5 | Loops reuse persistent nodes (0 extra nodes) |
| After `doorsClose` + loops off (settled) | **11** | 25 | 5 | Transient one-shot nodes disconnected on end |
| 12 rapid overlapping `rattle` triggers | **35** (8 active one-shots) | 25 | 5 | Voice cap enforced at <= 8 overlapping one-shots |

## Loop click check

- `sight` start/stop max sample-to-sample delta: `0.0057` (smooth 120 ms linear ramp, no clicks).
- `wind` start/stop max sample-to-sample delta: `0.1256` (smooth 250 ms linear ramp over filtered noise, no clicks).
- `doors` roar loop ramps up over 1.4 s on `doorsOpen` and fades out over 2.0 s on `doorsClose`.
