# Look development notes

## Scale

1 Blender unit ≈ 25 cm of real puppet (Arthur ≈ 1.0 BU ≈ 25 cm tall). So 1 mm of real
clay = 0.004 BU (`MM` in `clay_materials.py`). All texture sizes, displacement heights,
subsurface radii and fingerprint ridge spacing (≈0.45 mm) are set in real millimetres.

**Depth of field.** For the same framing, relative depth of field scales with scene size,
so a real f-stop N on the 25 cm puppet equals f/(N/4) in this 4×-scale scene. Turnarounds
use f/2.8 here (≈ f/11 real); macros f/1.4 (≈ f/5.6 real). This gives the shallow,
miniature focus fall-off of a real stop-motion set without tilt-shift tricks.

## Clay material layers (`tools/blender/clay_materials.py`)

| Layer | Where | Technique |
|---|---|---|
| Thumb dents, pushed surface, tool streaks | true displacement | smooth Voronoi + low noise + anisotropic noise in two directions, masked into patches |
| Fingerprints | displacement | per-cell concentric ridges (Voronoi distance → sine), warped, only inside sparse "handled" patches, never tiled everywhere |
| Smudges | colour + roughness | stretched noise: a little darker and smoother where fingers worked |
| Grain, pits, particles | bump | high-frequency noise + sparse tiny Voronoi pits |
| Mottling, specks, stains | colour | low-frequency value/hue variation, foreign-clay specks, irregular dirty blotches |
| Grime in creases | colour | Cycles AO node over ~3 mm |
| Dust on up-facing parts | colour | geometry normal Z × noise |
| Paint masks | colour | "mask" colour attribute written by the sculpt (nose/ear red, scalp, flush, soles) |
| Response | BSDF | roughness 0.65–0.95, specular 0.28, SSS 0.02–0.1 with ~0.8 mm radius, almost no sheen |

Large/medium layers use true displacement on the dense sculpted vertices (~0.3 mm real
per edge). Cycles adaptive subdivision on top is opt-in (`--adaptive`, capped at 2
levels, 2 px dicing): at 5 levels / 1 px it froze the render PC on a macro view.
All patterns are object-space and deterministic: nothing flickers between frames.

## Lighting rigs (`build_arthur.py --light`)

* **technical** — neutral mid-grey sweep, soft 5200 K key, broad fill, top and back
  light, AgX Base Contrast, exposure −0.8. For judging shape, colour and material only.
* **cinematic** — dark sweep, a small warm practical (≈2700 K), cool desaturated window
  light from behind, faint warm bounce, AgX Medium High Contrast. Stand-in for the
  apartment until the set exists.

## Tuning log

| Iteration | Change | Why |
|---|---|---|
| v2-1 | layered material system introduced | v1 rejected: smooth, glossy, toy-like |
| v2-2 | palette re-sampled from reference, technical exposure −0.8 | colours were pale/desaturated |
| v2-3 | dust/sheen cut on shorts and boots, stains added, knit made irregular | wool read grey, knit read as printed chevrons |
