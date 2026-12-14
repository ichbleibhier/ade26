# Head/hair review, round 1 (independent, images only)

Inputs looked at: `docs/reference/page01_img0.png`, `docs/reference/arthur_turnaround_crop.png`,
`renders/arthur/refcrops/ref_front|ref_threeq|ref_side|ref_closeup.png`, and every file in
`renders/arthur/review_r1/` (01-10, landmarks.json, defects_closeups.png, defects.md).
Units below: "eye" = one eyeball diameter in the front view; "ED" = reference eye distance
(24 px in the 200 px front crop).

## 1. Verdict table

| Component | Verdict |
|---|---|
| skull/cranium shape | REJECT |
| forehead | REJECT |
| face length & lower face | REJECT |
| cheeks | REJECT |
| jaw & chin | REJECT |
| side profile | REJECT |
| eye size & placement | REJECT |
| pupils & gaze | REJECT |
| upper lids | REJECT |
| lower lids & bags | REJECT |
| brows | REJECT |
| nose (front) | REJECT |
| nose (profile) | REJECT |
| mouth | REJECT |
| ears (shape) | REJECT |
| ears (placement) | REJECT |
| hair silhouette (front) | REJECT |
| hair silhouette (side/back) | REJECT |
| hair strand character | REJECT |
| neck/attachment | REJECT |
| construction quality (gaps, seams, spikes, jaggies, stubs) | REJECT |
| overall identity/expression | REJECT |

Nothing is approved this round. Closest to passing: gaze direction (both pupils look up and
to the same side, as in the reference) and the overall mouth width (corner residuals are
under 2 px). Both are still rejected for the construction and placement problems below.

## 2. What is wrong and exactly what to change

### Skull/cranium shape
* Wrong: in 07 front/threeq the cranium is boxy. It has flat vertical temples, a squared
  upper-outer "corner" over each brow and a flattened top. In 04 the cyan cap shows above the
  magenta outline across the whole top of the head, so the reference dome is taller and wider
  at the top. The reference head (ref_front, turnaround) is a smooth tall egg/dome that is
  widest at temple height and narrows only slightly toward the jaw.
* Change: raise the crown by about 1/2 eye and widen the upper skull at temple height by about
  1/3 eye per side, so the outline above the brows is one continuous round arc with no corners.
  Remove the flat temple planes.

### Forehead
* Wrong: 07 front, 09 and the defects eyeR/eyeL panels show a heavy skin-coloured brow-bone
  shelf with furrows, overhanging the eyes like a troll or Neanderthal. In the reference
  (ref_closeup, 09 left) the forehead is a smooth, tall, gently curved surface. It has at most
  one or two faint horizontal creases, and the brows are separate dark clay rolls placed on it.
* Change: delete the brow-ridge shelf completely. The forehead must flow smoothly from the
  hairline down to the upper-lid crease with no overhang; in profile it should be a straight
  or slightly convex slope. Add at most two shallow horizontal creases at mid-forehead.

### Face length & lower face
* Wrong: landmarks put the mouth centre 4.6 px (about 1/5 ED) too high and the chin 4.2 px too
  low. The philtrum is too short and the area under the mouth too long and puffy. In 01/07 the
  nose bulb almost touches the mouth line; the reference has a clear vertical philtrum strip
  (with a visible crease in ref_closeup) of about 3/4 eye between nose bottom and mouth. The
  render's lower face is also busy, with a swollen lower-lip pad and jowls. The reference lower
  face is a broad, calm, flat-fronted slab.
* Change: move the mouth line down by about 1/5 ED (about 1/4 eye) and shorten the chin pad
  below it by the same amount. Add a shallow vertical philtrum crease. Flatten the area between
  the mouth and chin into one smooth convex plane.

### Cheeks
* Wrong: 07 front and 10 show deep carved nasolabial grooves, a second fold under the eye
  bags, and a horizontal step across each cheek at nose-bottom level. These read as old and
  grumpy. Reference cheeks are smooth, full and flat-sided, with no grooves (ref_closeup, 10 left).
* Change: remove the nasolabial grooves and the horizontal cheek step entirely. Fill the cheeks
  so the face side is a smooth, slightly convex plane from the eye bags to the jaw.

### Jaw & chin
* Wrong: in 10 (front and 3/4) the chin is a bulging pad with a dark undercut crease where it
  meets the neck, and a lumpy, faceted jaw corner on each side. In 07 side the jaw underside is
  a flat horizontal shelf with a step. The reference jaw is a soft, wide U that blends into a
  thick neck without an undercut, and the chin is soft and slightly receding.
* Change: remove the undercut at the jaw/neck junction (fill it). Round the jaw corners into
  one continuous U curve. Pull the chin front back by about 1/3 eye so it sits behind the
  lower-lip line in profile.

### Side profile
* Wrong: in 03 and 07 side, the brow shelf projects as far as the nose root, so the nose seems
  to hang from under a ledge. Below the mouth the profile drops vertically and then turns into a
  flat horizontal chin shelf. The reference profile (ref_side, 03 left) runs: sloping forehead,
  slight dip at the nose root, big forward bulb, then a long backward slope through a slightly
  pouted lip to a receding soft chin, with no horizontal shelf.
* Change: remove the brow projection so the nose root is the most recessed point of the upper
  face. Slope mouth to chin backwards about 20-25 degrees from vertical. Replace the flat
  under-jaw shelf with a curve that meets the thick neck about 1 eye behind the chin.

### Eye size & placement
* Wrong: the eyeballs are roughly the right size, but they sit too low (landmark residual
  +2.5 to +3.0 px, about 1/8 ED) and too deep, sunk in sockets under the brow shelf (07 front,
  09). In the reference the eyeballs are large, bulge forward, sit high on the face, almost
  touch the nose bridge, and their upper surfaces are the most forward point above the nose.
* Change: raise both eyeballs by about 3 px of crop (about 1/8 eye) and bring them forward by
  about 1/4 eye, so they sit proud of the face instead of in a socket. Bring them about 1/10 eye
  closer to the nose so the bridge reads narrow between them.

### Pupils & gaze
* Wrong: the gaze direction (up and to one side) matches. But the pupils are glossy black
  hemispheres stuck on the eyeball surface. In the defects "eyeL side" panel the pupil sticks
  out of the eye silhouette as a cone/bump. In front views the pupils sit fully on the white,
  below the lid line. In the reference the pupils are flat, small, dark brown/black discs
  painted flush, and their top edge is tucked just under the heavy upper lid.
* Change: make the pupils flush with the eyeball surface (zero protrusion), about 15% smaller
  in diameter, and move them up so the upper lid covers the top 1/4 of each pupil.

### Upper lids
* Wrong: the render lid is a thin rim covering only the top 15-20% of the eyeball, and its line
  slopes down toward the nose (09 middle and right), which reads angry or alert. The reference
  lid is a thick rolled clay band (about 1/4 eye thick) covering the top 35-40% of the eyeball,
  with a line that is nearly level or droops slightly toward the outer corner. This is the
  single biggest expression carrier: tired and sad.
* Change: thicken the upper lid to about 1/4 eye and lower its edge to cover about 40% of the
  eyeball. Tilt the lid line so the outer end sits slightly lower than the inner end (the
  opposite of now). Give it a soft rounded lip, not a sharp rim.

### Lower lids & bags
* Wrong: the bags are carved as sharp parallel grooves (09, defects eyeR front) with a faceted
  step underneath. In the defects "eyeR left" panel a hard-edged socket opening and the eyeball
  edge show through. The reference has a soft lower-lid roll hugging the eyeball and one or two
  puffy, rounded bag rolls below it, as sausage-like added clay, not cuts.
* Change: build a soft lower-lid roll, about 1/6 eye thick, that touches the eyeball all around
  with no visible gap. Under it, add one full rounded bag roll (about 1/4 eye tall) and a fainter
  second one. Remove the carved grooves.

### Brows
* Wrong: in 08 front and 09 the brows are two short brown sausages parked at the hairline,
  almost horizontal, about 1.5 eye above the eyes, so they read as part of the hair. The
  expression is being done by the skin shelf instead. In the reference the brows are long,
  dark, textured clay rolls that sit just above the upper-lid crease (about 1/2 eye above the
  lid). They run from the nose bridge out past the outer eye corner, with the inner end raised
  (sad/worried arch).
* Change: move each brow down by about 1 eye so it sits about 1/2 eye above the upper lid.
  Lengthen it so it spans from the nose bridge to about 1/3 eye past the outer eye corner.
  Raise the inner end by about 1/3 eye relative to the outer end. Keep it as a separate
  sausage on the skin.

### Nose (front)
* Wrong: the render nose (01, 07 front) is a long narrow bridge ending in a tall pear-shaped
  bulb that is narrower than one eye. The reference nose is a big round potato bulb about as
  wide as one eye, starting right between the eyes, with a short bridge. Most of its volume is
  the bulb, overlapping the lower inner eye area. Landmark nose tip is 2.9 px too high.
* Change: widen the bulb by about 30% so it is as wide as one eye, and make it rounder (as
  tall as it is wide, not taller). Shorten the visible bridge by about 1/3. Lower the tip by
  about 3 px (about 1/8 eye).

### Nose (profile)
* Wrong: in 03 and 07 side, the nose root is hidden under the brow shelf, and the bulb hangs
  down and back toward the lip with a pinched underside. Tiny nostril nubs stick out under the
  nose (side view, below the bulb). The reference profile bulb is a big rounded ball that
  projects forward and slightly down, with a smooth underside meeting the philtrum at about a
  right angle.
* Change: after removing the brow shelf, let the nose root start at the forehead slope. Make
  the bulb's underside a smooth, full round curve, and remove the nostril nubs (the reference
  shows no nostril detail in profile).

### Mouth
* Wrong: in 10 the mouth is a deep incised groove with a raised sausage lip rim and pits at
  both corners, plus a big swollen lower-lip pad below. The line is almost flat with dropped
  corners. The reference mouth is a simple soft line (a shallow crease), gently arched like a
  frown, with a slightly protruding lower lip, no corner pits and no rim.
* Change: replace the groove and rim with a single shallow crease. Arch it so the centre sits
  about 1/6 eye above the corners. Remove the corner pits. Reduce the lower-lip pad to a subtle
  roll about 1/3 of its current projection.

### Ears (shape)
* Wrong: in 01, 07 front and the defects earR/earL front panels, the ears are wide horizontal
  ovals, thin, and stick straight out sideways like wings, with lumpy, wobbly rims. In the side
  view they are round enough. The reference ears are big, nearly circular, thick clay discs,
  cupped forward toward the camera, with a simple deep inner bowl and a smooth rolled rim.
* Change: make the front-view ear shape nearly round (height about 90% of width; it is wider
  than tall now). Rotate each ear forward by about 25-30 degrees so the bowl faces the front
  camera. Smooth the rim into an even roll. Thicken the disc by about 50%.

### Ears (placement)
* Wrong: landmarks put the ears too far out and too low. Right ear top +13.1 px out / +3.8 px
  down, left ear top +4.7 / +4.1; bottoms +6.6 / +5.5 px low. That is up to half an ED too wide
  on the right and asymmetric. In the reference front view the ear top is level with the top of
  the eyeball and the ear bottom is level with the mouth.
* Change: raise both ears by about 4-5 px of crop (about 1/5 eye) so the top is level with the
  top of the eyeball. Move the right ear inward by about 10 px and the left by about 4 px, so
  both stand symmetrically and attach closer to the head side.

### Hair silhouette (front)
* Wrong: in 06 the overall fan width is roughly right. But the render has a solid brown "cap"
  band across the top of the forehead (magenta arc), where the reference shows a bald, high
  forehead dome running up into a receding hairline. The reference mass also reaches lower at
  the sides, down to ear-top level (cyan at both sides), and the render is missing that.
* Change: move the hairline back by about 1 eye so the forehead dome is bare. Remove the cap
  band from view in the front. Add side strands that root just above the ears and fall down
  and outward to about ear-top height.

### Hair silhouette (side/back)
* Wrong: in 03 and 08 side the hair is a mohawk/brush clump on the back of the crown, all
  pointing up, sitting on a visibly painted brown patch with bare skin in front of and behind
  it. In defects back/backq, strands are planted sparsely in a brown cap with a hard edge
  line, and skin shows between them. In the reference (ref_side, turnaround back) the strands
  root over the whole top and back of the skull down to about ear-top height. They radiate in
  all directions and droop outward and down at the back.
* Change: spread the roots over the full crown and back of the skull, from the receding
  hairline to about 1/2 eye above the nape. Point the back strands outward and downward, not
  up. Remove the visible cap edge: either no cap, or a cap that is fully hidden under the strands.

### Hair strand character
* Wrong: the render strands are thin twigs with Y-forks and angular kinks. They read as dead
  branches or a bird's nest, and there are far too many fine ones (06, 08, defects back). The
  reference strands are thick, unbranched clay ropes or dreadlocks of fairly even thickness.
  They have gentle curves, a slightly twisted or textured surface, and blunt rounded tips.
  There are fewer of them (about 30-40 visible).
* Change: remove all branching. Make each strand about 2x the current thickness (about 1/5
  eye in diameter), with smooth single curves and a rounded blob tip. Reduce the count to
  about 35-45 strands.

### Neck/attachment
* Wrong: in 01/03/07 the neck is a thin cylinder about half the jaw width, with a hard
  undercut where it meets the jaw. The reference neck is thick, nearly as wide as the jaw, and
  disappears straight into the turtleneck.
* Change: widen the neck to about 85% of jaw width and blend it into the underside of the jaw
  with a smooth fillet (no crease).

### Construction quality
* Wrong (visible in images, despite the clean numbers in defects.md):
  * Hard horizontal tone bands across the face in every side view (07/08 side: at eye level,
    nose-bottom level and jaw level) and a hard-edged diagonal light patch across the face and
    neck in front and 3/4 views. These look like seams or normal discontinuities. If they are
    only the light or shadow setup, prove it with a render where they are gone.
  * The hard-edged socket opening around the right eyeball (defects "eyeR left").
  * Pupils protruding from the eyeball (defects "eyeL side").
  * Lumpy, wavy ear rims (defects earR/earL front).
  * Mouth-corner pits and a jagged lip rim (defects mouth front/threeq).
  * Nostril nubs (side views).
  * Hard edge of the hair cap with sparse planted stubs (defects back/backq).
  * The jaw/neck undercut crease (10).
* Change: fix each item above. Re-render the same close-up set and show each one is gone.

### Overall identity/expression
* Wrong: the render reads as an angry, gnarled old troll or Muppet villain: heavy brow
  shelf, open alert eyes, carved wrinkles, twig hair. The approved Arthur is gentle, sleepy
  and sad: smooth dome head, heavy half-closed lids, raised inner brows, big soft round nose,
  a small calm frown, and big cupped round ears.
* Change: covered by the items above. The lids, brow shelf and lower-face smoothing decide
  most of it.

## 3. Five changes that would most improve likeness (priority order)

1. **Remove the brow-bone shelf and rebuild the eyes' frame.** Give him a smooth forehead,
   heavy upper lids covering about 40% of the eyeball, eyeballs raised and brought forward,
   flush pupils tucked under the lid, and dark sausage brows moved down about 1 eye with the
   inner ends raised.
2. **Smooth the lower face.** Delete the nasolabial grooves, cheek step and jowls. Lengthen
   the philtrum by about 1/4 eye. Turn the mouth into a single shallow arched crease. Make the
   chin soft and receding, blending into a thick neck with no undercut.
3. **Reshape the skull into a round tall dome.** Crown about 1/2 eye higher, temples about 1/3
   eye wider per side, no flat planes or corners.
4. **Rebuild the hair.** Use thick, unbranched clay ropes (about 35-45 of them, about 2x
   current thickness, rounded tips), a receding hairline, and roots spread over the whole crown
   and back, drooping outward and down at the back.
5. **Fix the ears and nose.** Ears nearly round, cupped forward 25-30 degrees, top level with
   the top of the eyeball, moved in symmetrically. Nose bulb about 30% wider (as wide as one
   eye), rounder, with a shorter bridge.
