# R10 head, candidate D (multi-view guide head): notes

Status: **blockout candidate, not finished, not approved.** Gate A review material only.

Script: `tools/sculpt/head_mv.py` (candidate C, `tools/sculpt/head_from_guide.py`, is
unchanged in behaviour and still reproducible. I added one option to it, `EYE_FILL = "sdf"`; its
default stays as before).
Meshes: `assets/meshes/arthur_r10/candD/` (`head.ply`, `hair.ply` (hair and brows), `eyes.json`,
`eyes_tilt.json`). The tilted meshes are not kept, to save space on C:. `--tilt` rewrites them as
`head_tilt.ply` / `hair_tilt.ply`.
Renders: `renders/arthur/r10_candD/`.

Rebuild: `python tools/sculpt/head_mv.py --tilt` (cache in `E:/tools3d/tmp/candd`, or set
`HEAD_MV_CACHE`). `--stage raw` writes the registered guide with no other edits.
`--face nose=cu,...` blends head_closeup's face in per feature (see below; off by default).

## Method

1. **Register.** head_mv (Y-up, +Z front) is mapped to candC's build frame:
   * mirror-symmetry yaw and roll (both under 0.1 deg);
   * a nose-down **levelling pitch of 20 deg**. The guide's profile has the brow-to-chin line
     about 20 deg chin-forward, the turnaround tilt;
   * **scale 0.23**, a compromise. Matching nose-tip-to-chin to candC made the head about 1.4x
     too big: the guide's lower face is long, as in the reference profile, while the
     reference fronts foreshorten it. Matching jowl width made the head too short. I checked
     0.23 with the calibrated cameras;
   * **chin front at z 0.740** (build), 18 mm above candC's chin, so the top of the head
     reaches the reference's height in the calibrated sheets.

   I tried a trimmed similarity ICP onto candC's face first. It converged to a small, still
   tilted head, so I replaced it with the landmark registration.
2. **SDF.** The guide has 11 small open boundary loops. They are fan-filled first; without
   that the inside fill leaked and the head was hollow. Inside/outside is classified on a
   coarse grid covering the whole bust, with exact distances near the surface on a 1 mm grid.
3. **Hair, the guide's own geometry, not procedural tubes:**
   * a morphological opening (6.5 mm) removes the strands;
   * the opened solid, low-passed (7 mm) and inset 3 mm, is the scalp in the hair zone;
   * at the back the scalp is also bounded by a rounded cranium (an ellipsoid), because the
     guide's back is its hair mass hanging as a wall to the nape;
   * everything of the guide outside the scalp (strands rooted 2 mm in) is the hair mesh, minus
     crumbs (under 400 faces) and anything below z 0.81 (the collar). Light Taubin smoothing.
4. **Face.** head_mv's own face, with a light 0.8 mm low-pass for the guide's surface ripple.
   * **head_closeup face blend: tried and rejected.** candC's face was mapped onto candD by a
     5-landmark similarity (eyeball centres, nose tip, mouth, chin); the landmark residual is
     17.5 mm, because candC's nose-to-chin is about twice candD's.
   * With lids, nose, mouth and cheeks all taken from the close-up, it read clearly worse:
     doubled lid edges, seams on the cheeks, a smaller, ball-like nose and a lumpy, doubled
     mouth (I rendered both variants next to each other in the close-up view). So every
     feature stays head_mv's. The code path stays available (`--face`).
5. **Eyes.**
   * Eyeballs (r 0.030 build, 0.033 world) sit 4 mm deeper inside the guide's lid blobs.
   * candC's aperture cut is reused (upper lid edge 9 deg, lower -42 deg, rounded margins),
     with a true-distance lid skin over the ball, so the ball never shows through the side of
     the head. Pupils look up and slightly outward (gaze as candC).
6. **Brows.** The guide's brow ridges (skin coloured) are kept on the head. Thin, worried dark
   clay rolls (inner ends high) are laid along them as part of the hair mesh.
7. **Mouth.** One incised down-turned line in the guide's lip crease (z 0.783).
8. **Neck and ears.**
   * Below a jaw line sloping up toward the ears, the guide's collar and shoulders are replaced
     by a neck stump that ends inside the round-9 collar.
   * The ears are protected by their side outline (an ellipse in y, z), so they keep their
     full shape. Anything else beside the jaw is cut.
9. **Placement.** Outputs are grown about candC's pivot exactly like candC, so the head sits on
   the round-9 body and collar. `--tilt` rotates the finished head back by the levelling pitch
   about the neck, for direct comparison with the turnaround.

## Iterations

d1–d14, each rendered head-only (and on the body where it mattered) next to the reference;
from d7 on also through the calibrated cameras (`r10_sheets.py`):
* d1: hair split too weak; collar left on.
* d2: the head turned out to be hollow (open mesh); fixed in d5 by closing the holes.
* d4–d6: scalp under the back hair mass; eyeballs poking through.
* d7: first calibrated sheets: top too low, ears too wide and low, nape too far back.
* d8: head raised; rounded cranium at the back. Silhouette overlap with the reference masks:
  front 0.84, three-quarter 0.75, side 0.78. These are diagnostic, not likeness; candC's last
  values were 0.785 / 0.772 / 0.787.
* d9: close-up face blend tried and rejected.
* d10–d14: collar left in the hair, slits and notches at the ears, and the collar slab under
  them, fixed in turn.

## Compared with the guide (`guide_vs_candD_*.png`)

Better than the raw registered guide: level, closed neck, open eyes with real eyeballs,
separate hair, dark brows, a clear mouth line, no collar or shoulders.
Kept from the guide: ears, profile, nose, cheeks, lids, skull, hair mass.

## What still differs from the reference (honest)

* **Face surface:** still lumpy and wrinkled (forehead furrows, cheek ripples). The reference
  is smooth clay with a few soft folds. More smoothing would round off the lids and the nose.
* **Eyes:** the lid edges are ragged at the inner corners (small shards, especially his right
  eye). The lids are thinner and less heavy than the reference's folded lids, and there are no
  separate bags.
* **Nose:** reads as a pear in profile, but from the front it is a narrow long drop. The
  reference's nose is broader at the base.
* **Head shape:**
  * wider and shorter than the Neutral face (a compromise scale; neither width nor height
    matches exactly);
  * the forehead is lower than the Neutral front shows, though close to the side view;
  * the ears are large and slightly too wide in the calibrated front sheet.
* **Hair:**
  * it is the guide's: many thick strands with rounded tips, denser and more sausage-like than
    the reference's thin hand-rolled strands;
  * at the back it is a solid mass with strand bumps, and its lower edge is cut flat at
    z 0.81;
  * a few skin-coloured strand stubs remain on the scalp at the hairline.
* **Neck:** under the jaw it is a plain cylinder with a flat jaw underside (hidden by the
  collar on the body). A small piece of the guide's collar remains under each ear lobe.
* **Tilt version** (`tilt/candD_tilt_*`): the head rotated back by 20 deg about the neck, and
  the neck stump is not re-fitted for it. Next to the turnaround side it looks tilted further
  back than the reference. So the turnaround's own tilt is probably smaller than 20 deg, and
  the level head may be over-corrected (pitched nose-down by perhaps 5-10 deg too much). I
  have not changed this: it needs a decision against the Neutral face, not the IoU.

## Final calibrated sheets (`sheets_candD/`)

Silhouette overlap with the reference masks (diagnostic, not likeness): front 0.826,
three-quarter 0.744, side 0.801.
* Front: the render's ears stick out beyond the reference's.
* Three-quarter: the far cheek and ear are fuller than the reference; the near hair is sparser.
* Side: the back of the head and the nape reach further back than the reference; the top of
  the hair is lower.

## Pass 2 (2026-12-15)

Script: `tools/sculpt/head_mv.py`. The only change to `head_from_guide.py` is a new global, `LID_CUT`. Its default of 0.01 keeps candC's behaviour unchanged. Outputs in `assets/meshes/arthur_r10/candD/`:
- head.ply: 401k verts, 15 MB
- hair.ply: 79k verts, 3 MB
- eyes.json

The separate tilt PLYs and `eyes_tilt.json` were removed.

I made seven builds (p1 to p7). Each was rendered with `candc_views.py` beside the Neutral face, the front turnaround, the side turnaround and the close-up, and judged by eye before the next change.

What changed, in the lead's order:
1. **Back of head.**
   - The guide's back hair wall is dropped behind the ears (`BACK_Y`, below `BACK_TOP`). The scalp there is now the rounded `CRANIUM` ellipsoid, so the slab is gone.
   - The back hair is 34 procedural clay strands (`back_strands`). The guide has no separable strands there, only a solid mass. Each strand lies on the skull for 20-55 % of its length, then lifts off and splays. The ends are ragged at about ear level.
   - Strand stubs on the forehead, scalp and temples are removed by a 4 mm morphological opening (`top_open`). Crust right above the ear tops now goes to the hair (`EAR_RZ_HAIR`).
2. **Neck.**
   - Wider and shorter neck ellipse, joined to the jaw underside with a larger blend (smin k 0.040 instead of 0.03).
   - The lower ear mask no longer protects the guide collar under the lobes (`EAR_RZ_LOW` 0.050, and only the ear itself below the lobe). A small sliver of collar still shows behind the lobe in the side view.
3. **Hair.**
   - The strand SDF shrinks by 1.1 mm at the root, plus 0.9 mm toward the tips.
   - Thick parts (tip balls, dense crown clumps) shrink by a further 1.8 mm.
   - A 0.8 mm low-pass removes the coral crust. The scalp inset drops to 1.2 mm, so flat hair sheets lying on the scalp sink into it.
   - Components under 800 faces are dropped. The strand layout is still the guide's.
4. **Face.**
   - Cheeks and forehead get a feature-masked low-pass (3.6 mm; 6 mm on the forehead, which also removes the two horn-like brow-crust lumps). The nose, lids and mouth are protected. The lids get only 1.3 mm.
   - Heavier upper lids (LID_UP 5 instead of 9, plus the surface pushed out 1.8 mm) and soft lower bags (surface pushed out 2.4 mm). Both deform the guide surface; no primitives were added.
   - The ragged inner-corner lid shards came from the aperture cut stopping inside the guide's bulky lower lid. Fixed by cutting further (`LID_CUT` 0.022) and raising the lower-lid edge (`LID_LO` -34 instead of -42). The lids now wrap the balls cleanly; see candD_eyes.png.
   - An extra opening at the aperture made the shards worse and is disabled (`LID_CLEAN = False`).
5. **Nose.** The guide nose is stretched sideways toward its base (`NOSE_WIDEN` 0.7). In the build frame the base is about 15 % wider. In the renders it still reads as a round ball rather than the reference's pear with distinct wings.
6. **Tilt.** Final levelling is 13 degrees (`LEVEL_FIX` 7 undoes 7 of the 20), applied to the finished meshes about the neck.
   - For comparison, `tilt/candD_level20_*` shows the same head at 20 degrees.
   - At 20 degrees the front silhouette fits slightly better, but the head looks down: the pupils go under the lids, and the side profile becomes vertical where the reference profile leans back.
   - At 13 degrees the eyes read like the Neutral face (pupils up under heavy lids) and the side profile leans back as in the turnaround.
   - The cost: from the front camera more of the chin underside shows than in the Neutral face.
   - Calibrated-camera silhouette IoU, diagnostic only (13 vs 20 degrees): front 0.781 vs 0.805, threeq 0.703 vs 0.691, side 0.726 vs 0.729.
7. **Ears.** Pulled toward the head beyond the root (x scaled by 0.86 outside |x| 0.115).

The IoU fell from pass 1 (0.826, 0.744, 0.801). In the overlays this is mostly the hair: the thinned strands and the removed back wall no longer fill the reference's hair fan (cyan at the top and back).

What still differs from the reference (from the side-by-sides, honestly):
- **Hair.** Much sparser and shorter than the reference fan. The reference has many long, thin, rising strands. Ours are short, twiggy strands from the guide plus a combed-looking layer of back strands. The crown has few long risers.
- **Face.** Wider and puffier in the lower face and jowls than the reference's long, flat face. This is the guide's shape and was kept under the minimal-edit rule. Some lumpiness remains around the cheek-nose creases.
- **Nose.** A ball, not the reference's broad pear with wings and nostrils.
- **Eyes.** Smaller and less bulging than the reference's big eyeballs. The upper lid shows a sharp shelf in profile.
- **Remaining defects.**
  - Some crust is left on the head above and behind the ears.
  - A small collar sliver remains under the lobe in the side view.
  - The ears keep the guide's concentric ripple in the bowl.
