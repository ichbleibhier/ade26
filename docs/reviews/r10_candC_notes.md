# R10 head, candidate C (guide-mesh head): notes

Status: **blockout candidate, not finished, not approved.** Gate A review material only.

## Round 4 (2026-12-15): back to the guide

Inputs: the lead's round-4 review (round 3 had regressed in identity: a sphere nose, torus ears,
ball-tip hair, a puffed lip band) and the owner's note that the raw head_closeup guide reads as
Arthur more strongly than any rebuild. Rule for this round: keep the guide's own features and
change only what is broken. Compare every edit against the raw guide, and revert any that makes
the head read less like the reference.

Method changes in `tools/sculpt/head_from_guide.py`:
* `--stage raw` writes the guide re-posed upright with no other edits, for the comparison
  renders.
* Nose: the primitive bulb, bridge and wings are gone. The guide's own nose is used: its hollow
  shell is filled slice by slice, then lightly low-passed (3 mm) and inflated a little.
  The pear warp is still in the code (`NOSE_WIDEN`, `NOSE_LIFT`) but set to zero. In k1-k3 the
  warp widened the base, and the result read less like the reference than the guide's own nose,
  so it was reverted.
* Ears: the guide's own ears (`GUIDE_EARS = True`). They are shifted down and back
  (`EAR_SHIFT`), thickened by 3 mm because the guide ears are paper-thin, and lightly
  low-passed. The core no longer overwrites them. The procedural disc ears are still in the code
  and switched off. The torus ears are deleted.
* Eyes: `GUIDE_LIDS = True`. The added lid shell, both bags and the crease folds are off. The
  eyeballs (r 0.037 build) sit inside the guide's own lid blob. The aperture is cut lower
  (LID_UP 9, LID_LO -42) with rounded margins. The k2 creased-fold lids were tried and
  reverted: they read as stacked rings, not clay.
* Mouth: the pout and the lip pad are removed. One incised down-turned groove sits in the guide's
  own lip crease (z 0.790 build). The guide's lower lip is kept. The lower-face low-pass is
  3.5 mm. The jaw extrusion now starts below the guide's chin (0.768), so the guide's chin is
  kept.
* Lower-face widening is off (WIDEN 0). Measured on the field, the guide's face width in front of
  the ears is already in the reference's ratio to eye spacing. The raw guide only looks wider
  because of its ragged mask rim.
* Hair: rebuilt as clumped, kinked strands (85 strands, r 0.0036, uneven thickness, no ball
  tips), within about the outer ear width at the front.
* Kept from round 3: the cranium core and profile, the forehead smoothing, the neck and the brows
  (outer ends shortened).

Iterations k1-k8 were each rendered next to the reference. From k4 on they were also rendered
next to the raw upright guide: `renders/arthur/r10_candC/rawguide_vs_candC_{front,closeup,side}.png`
(the raw guide's own views are in `rawguide/`).

What still differs from the reference (honest):
* Eyes: smaller and narrower than in the turnaround front. The lids are the guide's blobs with a
  cut aperture, not the reference's heavy folded lids with puffy bags. In the side view the lid
  area still shows terracing rings from the guide.
* Ears: the guide ears read right in shape, but the stalk where they join the head is ragged
  (small flaps, visible in the front and mouth close-ups), and from the front they are less
  round and less full than the reference discs.
* Nose: the guide's nose is smaller and rounder at the tip than the reference's long pear and
  sits a little low. There is a small nostril pit on the side.
* Brows: still rod-like and heavier than the reference's thin worried arcs. In profile the outer
  end stands off the lid.
* Hair: thicker and denser at the crown than the reference, with not enough long splaying
  strands to the sides. Some small knobs remain where strands end.
* Head on neck: the head-only renders show a long smooth neck column. On the body it hides in the
  collar.
* Compared with the raw guide: the upright face, the open eyes and the clean skull and neck are
  improvements. The guide's heavy closed-lid look is weaker in candC.

## Round 3 (blind Gate A review REJECT, `docs/reviews/r10_gateA_review.md`)

Candidate C was kept as the base: its shell, width/height and ear height stay. Seven render-and-compare rounds (h1-h7) followed the reviewer's priority order. Each round checked the front, side and close-up views.

1. **Profile.**
   * The forehead now slopes back from the brow into the crown (the front of the dome closes faster than the back).
   * There is a full occipital bulge: the back depth of the cranium core went from about 0.08 to about 0.12, so the grid grew to y = 0.135.
   * The bulging eyes, heavy lids and thick brows form a shelf in front of the forehead.
   * The new nose projects well ahead of the brow.
   * A soft lip pout sits in front of a receding chin.
   * The neck is thicker (about 0.6 of head height deep) and its front leans back as it drops. It joins the jaw underside with a wide fillet, so chin, jaw and neck read as one sloping curve.
2. **Eyes and brows.**
   * Eyeballs are 1.3x the radius (0.040 build, 0.044 world), pushed 9 mm forward so they bulge.
   * The upper lid sits higher (edge at +13 deg), so the eyes are about half open as in the turnaround and close-up.
   * Upper lid rolls are heavier and there is a second bag under each eye.
   * Pupils scale with the eye: in `eyes.json`, `head_scale` is set so the pupil radius is 0.4 of the eye radius. This is the only reason `head_scale` changed.
   * The brows are now thick sausage rolls (radius about 9.5 mm, about 2x before), laid on the front of the lid domes. Inner ends are raised and outer ends slope down past the eye corner.
   * The forehead and glabella are low-passed, which removed the scowl wrinkles.
3. **Nose and mouth.**
   * The guide's thin-shell nose is replaced, not edited. Its region becomes a solid face plane, the leftover nostril shards are cut away, and the seam is smoothed.
   * The new nose is a broad bridge from the brow into a round bulb about 7 cm wide (build frame), centred about 3.6 cm below the eye centres, with merged nostril wings.
   * The mouth moved up (z 0.797, build frame) close under the nose. The extra crease under the nose is gone, and the down-turn is stronger.
4. **Ears.**
   * A thick rolled helix rim (tube radius about 10.5 mm, so about 2.1 cm thick).
   * A concave bowl set behind the rim, a soft antihelix ridge, and a concha/tragus mass at the root.
   * Turned 62 and 66 deg forward from the side plane, so the bowl faces the front camera.
   * Front-view size is kept.
5. **Hair.**
   * 50 thick strands (radius about 4.7 mm, about 1.6x before), each with a rolled knob at the tip.
   * Crown strands rise and sweep back; a short side fan stays within the ears' width.
   * A short fringe falls forward to just above the brows, and strands lie down to the brows at the temples.
   * Ten strands lie on the back of the head down to ear level with their ends flicking out, plus seven sweep back off the crown.

Measured on the build-frame head (before ears): cheek width / brow-to-chin 0.95, and skull top above the brows / brow-to-chin 0.15.

### What still differs after round 3 (honest)

* **Nose.** It reads as a round ball on a bridge. The close-up and turnaround nose is more of a pear: wider and flatter at the base, narrowing up into the bridge.
* **Ears.**
  * They read as a rim ring around a shallow dish. The reference ear is a fuller, puffier disc whose rim merges into the bowl.
  * In the calibrated front sheet the reference ears are still larger and reach further out.
  * In the side view they are about as tall as in the front view, where the reference side ear is smaller. The reference is inconsistent here, as the reviewer notes, and I kept the front size.
* **Eyes and lids.** The lid domes are round and smooth and can read a little "goggle"/frog. The reference lids are heavier folds with stacked creases.
* **Hair.**
  * Uniform tube strands with round knobs read somewhat like matchsticks. The reference strands are irregular, twig-like and clumped.
  * The back coverage hangs down in strands rather than forming a swept-back mass.
  * The front silhouette is narrower and taller in the middle than the reference's wide low fan.
* **Mouth.** The groove is slightly ragged at the corners on the pout. The pout reads a little as a muzzle band from low angles.
* **Neck and collar.** In the head-only renders the long sloping neck is visible. On the body, the round-9 sweater still shows over the chin. Collar fit is the body lane's job.
* **Surface.** No clay texture yet.

## Round 2 (lead review, 2026-12-15)

The lead's verdict on round 1: the face was right, but at normal size the head read as a tall bald pillar. In priority order, these changes were made. Each one was rendered with `candc_views.py` and compared with the reference across iterations g1 to g6, with the build frame measured every time (`measure()` in the script prints it).

1. **Cranium height.**
   * The skull above the brows is now a broad dome with a slightly flattened superellipse profile (`DOME_*`), about as wide as the forehead.
   * Skull top above the brows is 0.16 of the brow-to-chin height. The lead measured the reference at about 0.17; round 1 was 0.34.
   * The back of the skull is rounded into the nape.
2. **Face proportion.**
   * The lower face is stretched outward beyond |x| > 3.5 cm: fully at the jowls, not at all at the eyes (`widen_lower_face`, +13 %).
   * The chin was moved down so mouth-to-chin is about equal to nose-to-mouth, as in both reference front views.
   * Cheek width / brow-to-chin now measures 1.00. The lead's reference figure is about 1.0; round 1 was 0.84.
3. **Jaw and neck.**
   * The flat-bottomed jowl column is gone.
   * The head cross-section at mouth height is extruded down to a rounded jaw underside (radius 2.2 cm) that rises toward the back of the head.
   * A short thick neck joins it with a soft fillet.
   * On the body, the chin now sits down in the sweater opening. In the head-only renders the neck is of course visible below the jaw.
4. **Ears.**
   * The guide's thin, side-facing cups were removed and replaced by procedural clay ears (`ears()`): D-shaped discs turned 46� and 50� forward from the side plane.
   * Each has a thick soft rolled rim, a shallow bowl and one soft inner fold.
   * They span roughly eye level to mouth level, at about 0.58 of the brow-to-chin height.
   * Left and right differ in size and turn.
5. **Hair.**
   * The hair is now about 108 strands, built as clumps of 2-4 that meet near a waist and splay at the tips.
   * Strand radius went from 1.9 to 2.9 mm (about 1.5x) and the strands have kinks.
   * Roots run down to just above the brows at the front.
   * Groups: crown risers, a wide sideways fan, a hairline row lifting back off the forehead, a few flops, and a longer back mass swept back.
6. **Smaller items.**
   * The mouth is carved at the reference height (lower). The pad is blended before the groove so the line stays clean.
   * The low-pass now covers the whole chin, which removed both the upper-lip ledge and the guide notches.
   * The nose tip is fuller (+2.4 mm) and smoothed. A weighted mesh-level Taubin pass removed the concentric terracing.
   * Lid margin rolls are softer and blended more widely, so they read less like a spectacle rim.
   * Lower bags are thicker.

The field cache now goes to `--cache DIR`, or to `HEAD_FROM_GUIDE_CACHE`, or to the system temp folder. It is about 200 MB and never goes in the repo.

## Method

The script is `tools/sculpt/head_from_guide.py`. It is reproducible: run `python tools/sculpt/head_from_guide.py` to rebuild everything. Its input is `assets/external/hunyuan_guides/head_closeup.ply`. It writes these files to `assets/meshes/arthur_r10/candC/`:

* `head.ply`: about 461k verts, watertight, one shell
* `hair.ply`: about 30k verts, made of the brows and the hair strands
* `eyes.json`: in landmarks.json format, with eye centres, `eye_radius`, `gaze` and a `source` note

1. **Orient.**
   * Convert the guide from Y-up to Z-up with the face toward -Y.
   * Fit yaw, roll and x-offset by mirror symmetry (KD-tree).
   * Pitch the face 33째 nose-down to undo the tilted-up close-up camera.
   * Apply a Y-shear (0.45, about the nose tip). It brings the upper face back over the mouth for the profile and does not change the front view.
   * Scale to 0.20 and anchor the nose tip on the round-9 head position. A final x1.10 grow matches the head to the calibrated reference cameras.
2. **Clean (signed-distance field on a 1 mm grid, then marching cubes).**
   * The guide is a thin face shell with no back of head. The script turns it into a signed distance field and fuses it with a hidden designed cranium core. The core is a loft of superellipse slices that follows the guide's measured cheek width.
   * Above the brows and temples, and beside the head, the guide's crusty hair shell and hallucinated junk are blended out into that core. The ears are protected by ellipse masks.
   * The face itself is untouched apart from a sub-millimetre low-pass. That includes the long face, broad flat lower face, pear nose, lids, frown and asymmetry.
   * The jowl outline is extruded down into a neck stump that tapers to the round-9 neck footprint.
   * After meshing: crumb removal and 6 Taubin passes. There is no inflation step.
3. **Eyes.**
   * Two eyeball spheres (r = 0.0341 after the grow) seated in the guide's lid blobs.
   * The almond aperture is cut in spherical angles: heavy drooping upper lid at about +7째 with droop, lower lid at -42째.
   * There is a lid shell that wraps the ball, a lower bag roll, and rolled lid margins.
   * Gaze is (0.3, -1, 0.12): up and to his left, as in the reference.
4. **Brows.** Separate dark clay rolls in `hair.ply`. Each brow is three overlapping rolls per side, projected onto the brow surface, worried arch, slightly different left and right.
5. **Hair.** About 75 hand-rolled tube strands (seeded, reproducible), in these groups:
   * crown risers
   * lying strands
   * side splays
   * a few hairline strands
   * short back strands

   Strands are rooted on the skull by ray-marching the field. Strands that would cross in front of the face are rejected.
6. **Ears.** The guide's own ears are kept, not rebuilt. The script shifts them down by 4 cm (in guide space, which undoes the tilted view) and thickens them slightly. They keep the guide's left/right difference.

## Review renders (`renders/arthur/r10_candC/`)

* `sheets_candC/`: calibrated-camera head sheets (front, threeq, side) plus overlays and a montage. They were made with `tools/review/r10_sheets.py --mode head`, unposed, on the round-9 body.
* `sheets_r9control/`: the same cameras and settings for the round-9 head (the control).
* `candC_*.png` (head only) and `candC_onbody_*.png` (on the round-9 sweater and body):
  * `front_vs_ref`: Neutral expression, turnaround front, and the render
  * `side_vs_ref`
  * `closeup_vs_ref`: low three-quarter view against the close-up
  * `nohair`: front, threeq and side
  * `eyes`: eye close-up
  * `mouth`: mouth and chin close-up
* `r9control_*.png` and `r9control_onbody_*.png`: the same views for the round-9 head.
* The review tool for these views is `tools/review/candc_views.py`, run under the render lock in Workbench.

## Iterations (each one rendered and compared with the reference)

| Problem seen in the renders | Fix |
| --- | --- |
| Pitch had the wrong sign | Fixed the sign |
| Brow crust low-pass left visor ledges | Replaced the low-pass with blending into the designed core |
| Upper face sat about 4 cm ahead of the mouth in profile | Y-shear |
| Head was boxy, with side seams | Core width now follows the guide's cheeks |
| Ear smoothing and morphological opening destroyed the ears and jaw | Replaced with ellipse masks and slight thickening |
| Ears were too high, then edge-on at 22째 yaw | Ears shifted down; final yaw is 0째, which read closest to both front views |
| Head was about 10% small against the calibrated cameras | x1.10 grow |
| Mouth low-pass damaged the nose and chin | Mouth low-pass restricted |
| A strand ran across the forehead like a headband | Face-crossing strands are rejected |
| Last rounds: stump band under the jaw, back of skull too square | Jowl outline is now read at mouth height and only the front half is extruded; back of skull curves into the nape; stronger side low-pass |

## What reads right (round 2, from the side-by-sides)

The head now reads as Arthur at normal viewing size:
* a broad, bottom-heavy face under a low dome;
* big disc ears seen almost face-on from the front;
* heavy lids with the pupils peeking up, worried brows, and a low down-turned mouth;
* a wide fan of hair giving the height.

On the body, the head sits down in the collar as in the turnaround.

## What still differs from the reference (round 2, honest)

* **Collar.** The round-9 sweater is a thin V/scoop collar. The reference has a thick rolled collar that the jaw tucks into. The yellow sweater front shows over the chin in the on-body renders. This is for the body lane.
* **Side profile.**
  * The cheek-to-ear side of the head is still a fairly flat plane.
  * The jaw underside reads as a crease line from low angles (it is hidden by the collar on the body).
  * The pose is upright; the reference views are tilted up.
* **Ears.**
  * Smooth and procedural; the inner fold is simpler than the reference's.
  * In the pure side view they look narrower than the reference ear, because they are turned forward for the front view. The front and side reference ears are not fully consistent with each other, and I chose the front view.
* **Hair.**
  * Silhouette and fan are in the right family.
  * Strands are more uniform and twiggier than the reference's soft hand-rolled clumps.
  * The back mass is still lighter than in the reference side view.
* **Nose.** Smooth now and a bit fuller, but still smaller and less bulbous than the reference's pear nose. There are two small guide pits on the bridge.
* **Eyes and brows.**
  * There is a small guide crust ledge above his right lid.
  * The brows are uniform rolls; the reference brows are irregular.
  * The eyes are less open than in the turnaround front.
* **Surface.** No clay surface texture yet.

## Round 1 assessment (superseded, kept for the record)

## What reads right (from the side-by-sides)

The front and three-quarter views read as the same character, much more than the round-9 control does:

* long, near-rectangular face
* broad flat lower face
* pear nose
* heavy drooping lids, with the pupils high under them
* down-turned low mouth line
* big forward ears
* worried arched brows

The round-9 control by comparison reads rounder, with a ball nose, bar brows and a hair cap.

## What still differs from the reference (honest)

* **Neck and collar fit (biggest visible fault on the body).**
  * The jowl column runs straight down, so the head reads as a tall block. In the reference the jaw tucks into a thick rolled sweater collar.
  * On the round-9 body the sweater front pokes through the chin (yellow patch in `candC_onbody_*` and `sheets_candC`). The round-9 collar is too small and too far forward for this head.
  * The fix needs a collar or body change, or a shorter, softer jaw-to-neck transition. I did not touch the body lane.
* **Side view.**
  * The cranium side between cheek and ear is still a flat, slab-like plane with a visible edge where the face mask meets the core.
  * The profile is upright, while the reference side and close-up are tilted up. That is expected for a neutral pose, but the forehead and back of the skull are less rounded than in the reference.
* **Nose.** Somewhat smaller and less bulbous at the tip than the reference's red pear nose. It also shows faint concentric terracing from the guide.
* **Eyes.**
  * Close to the Neutral face (heavy lids, low aperture), but less open than the turnaround front.
  * The lid margins read a little like a spectacle rim, crisper than the reference's soft puffy lids.
  * The lower bags are weaker than the reference's stacked bag folds.
* **Brows.** Right shape and placement, but smooth, uniform rolls. The reference brows are thicker at the inner end, darker and more irregular.
* **Hair.**
  * Silhouette is in the right family: risers on the crown, a side fan, swept back.
  * It is sparser and more like sticks than the reference, which has many more thin, kinked, clumped strands and a fuller mass at the back and sides.
  * From the front the scalp reads too bald above the brows.
* **Mouth and chin.**
  * The mouth line is right in position and droop.
  * The guide's upper-lip ledge and stubble texture show as a horizontal ridge above the mouth that the reference does not have.
  * The chin area is plain.
* **Ears.** Shape and size read right from the front. In the side view the rims are thick and rubbery, and the inner folds (from the guide) are noisier than the reference's simple clay cup.
* **Surface.** The clay texture (thumb marks, pits) is not modelled. That is a materials and detail-pass job.

The diagnostic silhouette IoU numbers that r10_sheets prints are not likeness measures and are not quoted here.

## Not done or out of scope

No rig, no expressions, no material work. The round-9 files in `assets/meshes/arthur/` are unchanged. Nothing has been committed.
