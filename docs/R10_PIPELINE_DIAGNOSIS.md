# Round 10: why the round-1-9 model looks inflated and generic

Investigation requested by the owner (round 10 directive, section 4). Round 9 is
archived as git tag `arthur-r9` (and `assets/blender/archive/arthur_r9.blend`).

## How every part was built (rounds 1-9)

Everything is a signed-distance field (SDF) in numpy, meshed with marching cubes
(`tools/sculpt/sdf.py`, `arthur_sculpt.py`, `parts_head.py`, `parts_hands.py`,
`parts_boots.py`). Shapes are made from **analytic primitives** (spheres, ellipsoids,
round cones, tubes, a superellipse "loft" for the face) joined with **smooth union**
(`smin`, polynomial, blend radius k of 1-5 cm on a ~1 m figure).

## What in that method causes the look the owner rejects

| Owner's complaint | Cause in the construction |
|---|---|
| Inflated, artificial, overly rounded forms | Every primary form is an ellipsoid or a superellipse cross-section: convex everywhere, no planes, no concave transitions. `smin` **adds volume** at every junction (`- k*h*(1-h)` term), so each join swells. Large k values (0.03-0.05 on the head) round off every plane change. |
| Head too round; face not long and vertical | The face is a loft of superellipse slices from a 13-row width/depth table; with exponents 2.0-3.3 every slice is a rounded rectangle, so the head is a stack of pillows. The cranium is one big ellipsoid fused on top. |
| Bulbous spherical nose | Nose = bridge tube + bulb sphere + tip sphere + droop ellipsoid + two wing spheres, smooth-unioned. Spheres give a ball silhouette from every view. |
| Thick horizontal lid bars, bar brows | Lids are tubes on arcs (constant round cross-section ~2 cm wide); brows are 5-point tubes of radius ~1 cm. A tube reads as a bar whatever its path. |
| Muzzle block / U-groove | Mouth mound and chin block are ellipsoids added in front of the face loft; their blend boundary is the groove. Nine rounds of offsets moved it but could not remove it, because it is intrinsic to "block on face" construction. |
| Circular dish ears | Ear = ellipsoid disc + torus-like rim tube: circular by construction. |
| Twig hair | Hundreds of procedurally placed tubes, each a random walk; density was raised to hide scalp. |
| Muscular body, superhero shoulders | Torso is a barrel ellipsoid, limbs are round cones (capsules) with shoulder cap spheres; the sweater is an offset shell of that body, so it reproduces the anatomy instead of draping over it. |
| Short block fingers, inflated glove palms | Fingers are tube chains with sphere knuckles and a "tip bar" tube; palm is ellipsoids. Tubes taper little; spheres give knuckle balls. |
| Plastic shorts | Shorts are an offset of leg capsules plus a waistband ring: no panels, no hang. |

## Why the review loop did not catch it

* The judge scored 36 separate rows; each feature was pushed to "acceptable" in
  isolation while the overall character stayed different. Nothing forced a holistic
  "is this the same character?" verdict first. (Fixed: `docs/reviews/R10_REVIEW_BRIEF.md`.)
* Landmark fitting used 14 points (eyes, pupils, nose tip, mouth corners, chin, ears,
  brows). Those can all match while the masses between them (cheek planes, face length
  below the eyes as perceived, nose volume) are wrong.
* Comparison cameras were fixed angles chosen by eye (front, 35 degree three-quarter,
  side), not calibrated to each reference view's actual rotation, height and lens.

## Consequences for round 10

1. The analytic-primitive SDF approach is kept only where it works (eyeballs, simple
   props). The head is rebuilt by **competing candidates** (gate A):
   * **B — reference silhouette reconstruction**: carve the head from calibrated front,
     side and three-quarter reference silhouettes (visual hull), smooth it into one clay
     mass, then sculpt features as displacements of that surface, not as attached balls.
   * **C — local image-to-3D guide** (Hunyuan3D-2 mini, owner-approved): generate guide
     meshes from the concept art, then rebuild/clean them in script.
   * **A — the round-9 head**, unchanged, as the control.
   All three are rendered with identical calibrated cameras and lighting; the strongest
   actual render wins.
2. Cameras are calibrated per reference view before any likeness measurement
   (`tools/review/calibrate_refs.py`, output `docs/reference/ref_cameras.json`).
3. The work follows the owner's gates A-H; no gate advances on checklist counts.
