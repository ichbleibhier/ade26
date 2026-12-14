# Arthur review, round 5 (head and body)

All files in `renders/arthur/review_r5` (01-18, landmarks.json, defects_closeups.png, defects.md) were viewed against the reference images. The renders are untextured clay, so this review judges geometry only. Images are cited by number.

Units used below:

- **eye**: render eyeball diameter, about 50 px in 11.
- **FH**: figure height, about 980 px in the 11/12/14 panels.
- **hand**: reference hand length, wrist crease to the middle fingertip, about 260 px in 11.
- **Landmark residuals** are render minus reference, in reference-crop px (±2 px reference error).

## 1. Verdict table

### Head

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Skull / cranium shape | APPROVE | 04 shows the dome and cranium width inside the reference outline, apart from hair-mask noise at the top. |
| Forehead | APPROVE | It has the reference's tall, smooth brow band in 07/08. The brows sit high. |
| Face length & lower face | APPROVE | These are the first real mouth/chin residuals, and all are within 2.7 px: mouth centre (-0.9, 0.2), corners (-1.0, 2.0) and (-2.3, 1.7), chin (2.7, -2.0). |
| Cheeks | REJECT | Flattening the pads left creases (see below). |
| Jaw & chin | APPROVE | The chin projects forward and down as the owner directed (07 side). The chin residual is within 2.7 px. |
| Side profile | REJECT | The mouth still juts as a beak ahead of the chin line (07, 13). |
| Eye size & placement | APPROVE | Eye residuals are within 0.9 px. |
| Pupils & gaze | APPROVE | Pupil residuals are within 1.5 px. The upward, sideways bored gaze matches the reference. |
| Upper lids | REJECT | Notch and flap where the lid meets the eyeball in side view. Crinkled outer ends. |
| Lower lids & bags | APPROVE | 09 shows a soft roll under each eye with a bag line below, matching the reference in placement and weight. |
| Brows | APPROVE | Brow residuals are within 2.5 px. The thick, dark, gently arched rope matches. |
| Nose (front) | APPROVE | The bulb's size and position match (nose residual 1.5 / -1.9). |
| Nose (profile) | APPROVE | The long bulbous droop in 07 side matches the reference side. |
| Mouth | REJECT | The lower lip is still a thick double-rimmed shelf, with a cleft at the centre. |
| Ears (shape) | APPROVE | They are wider than tall with a soft rim, as the owner directed (defects ear panels). |
| Ears (placement) | APPROVE | ear_L is within 2.1 px. The ear_R x offset (+17 to +20) comes from the turned reference and was not judged, per the owner. |
| Hair silhouette (front) | APPROVE | 06 spreads overlap to roughly the reference width. The right side is a little higher and spikier, which is acceptable. |
| Hair silhouette (side/back) | REJECT | Bare scalp at the back of the crown, and the hair stops well above the collar (14). |
| Hair strand character | REJECT | The strands are still branching twigs with Y-forks and knob ends, not clumped ropes (08). |
| Neck / attachment | APPROVE | Dressed, the jaw now sits on the collar in front (01, 11, 18). The bare column shows only in the undressed panel 07. The back gap is handled under collar and back hair. |
| Construction quality | REJECT | Lid notch, lip rim and nail fraying, and a collar slit. |
| Overall identity / expression | REJECT | The beak mouth and creased cheeks read grumpy-old, not the soft droopy-sad reference. On the body, the head is too big. |

### Body

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Overall proportions | REJECT | The head is about 1/7 too wide for the body, and the collar line is about 1 eye low. |
| Shoulders & neck line | REJECT | Still a flat horizontal shelf with no slope from the collar down to the deltoid (11, 14, 15). |
| Torso / sweater silhouette | REJECT | Reads as a crossbar: the sleeves and chest form one horizontal tube, and the hem is a hard rolled edge sitting flush on the waistband. |
| Sweater collar | REJECT | The roll is about 1/2 the reference height, and at the back it drops below the ear line. |
| Sleeves & cuffs | APPROVE | 12 and 13 show a thick roll cuff tight to the forearm at the sleeve end, with no gap. Its height and thickness match the reference. |
| Suspenders & buckles | APPROVE | The straps lie on the sweater over the shoulder in the side close-up and run parallel down the back. Adjusters and clips are present. |
| Shorts (shape, waist height, length) | APPROVE | The waistband is about 25 px lower than the reference, not higher. Shorts height is about 275 px against the reference's 290. Keep as is (see ruling). |
| Arms (length, curve, resting pose) | REJECT | The arms hang about 35 px (about 1/7 hand) too far out on each side (15). |
| Hands | REJECT | Length now matches, but the fingers are splayed separate sausages with ball tips (11, 14). |
| Legs & knees | APPROVE | The short, straight, thin legs match the reference's length and spacing (11, 15). |
| Socks | APPROVE | A short turned band at the right height. The rib and slouch are left to materials. |
| Boots | REJECT | Long, low, tapered toe. The laces float in a short ladder at the top only. |
| Back view | REJECT | Flat sweater shelf, exposed neck between the ears, short back hair, ball fingertips (14). |
| Stance / posture | REJECT | Upright and straight. The reference is round-backed with the head tilted up. |

## Ruling on the sweater vs shorts concern (measured in 11, 15 and 18)

| Measure (11, px of about 980 FH) | Reference | Render |
|---|---|---|
| Chin | about 300 | about 380 |
| Collar top | about 310 | about 350 |
| Sweater hem / waistband top | about 490 | about 515 |
| Shorts hem | about 780 | about 790 |
| Visible sweater, chin to waistband | about 190 (19% FH) | about 135 (14% FH) |
| Shorts height | about 290 | about 275 |

You are right that the sweater reads as a band, but the cause is not the hem or the waistband.

- **The bottom is not the problem.** The render waistband is already about 25 px *lower* than the reference, and the shorts are already about 15 px *shorter*. Lowering the waistband or pulling the hem down would make the shorts shorter than the reference.
- **The top is the problem.** The sweater is short because its top starts about 50-80 px too low:
  - The head is too big and untilted, which pushes the chin about 80 px down.
  - The collar and neck base sit about 40-50 px (about 1 eye) low.
- **The band look comes from the shape.**
  - The shoulders are a flat shelf at the same height as the sleeves, so chest plus sleeves read as one horizontal tube from cuff to cuff.
  - The hem is a hard rolled tube sitting flush on the waistband.
  - In the reference, the sweater is a sloping cone from the collar out to the deltoids. It ends in a soft, unrolled edge that blouses over the waistband and bulges past the shorts at the hips.

What to change:

| Part | Change |
|---|---|
| Waistband | Do not move. The shorts row stays approved. |
| Sweater hem height | Do not move up or down as a line. |
| Hem edge | Replace the rolled tube edge with a soft overhang. It drops about 1/4 eye (12 px) below the current hem at the front, enough to cover the top edge of the waistband and the tops of the suspender clips. At the sides it bulges about 1/4 eye outward past the shorts. No rib roll. |
| Top of the sweater | Raise the collar and neck base by about 1 eye (45-50 px, about 5% FH). Taper the rise to zero at the deltoid, so the shoulder line slopes about 25-30° from the collar down to the shoulder point. |
| Head | Scale 0.87 and tilt up about 10° in the rest pose (see Overall proportions), so the chin lands at about 320-330. |

Together these give a visible sweater of about 185 px, chin to waistband, against the reference's 190.

## 2. Rejects: what is wrong and exactly what to change

### Cheeks
**What is wrong**
- 07 front and 08 front:
  - A vertical marionette fold runs down from each mouth corner to the jaw.
  - There is a raised ridge along each nasolabial line.
  - There is a squared jowl bump at each lower jaw corner.
- 07 and 08 3/4: a diagonal crease runs from under the nose to the jaw.
- The reference cheeks are broad, smooth, fleshy pads, with only a faint nasolabial line in 13 side and the close-up.

**Change**
- Remove the marionette folds and the 3/4 diagonal crease completely, with no incised line.
- Reduce the nasolabial ridge to a soft valley about 1/10 eye deep.
- Round the jowl corners outward by about 1/6 eye, so the lower-face outline in front is one continuous U from ear to ear.

### Side profile
**What is wrong**
- 07 side and 13 render: the upper lip bulges and the lower lip projects about 1/3 eye ahead of the chin, forming a beak.
- There is a deep notch under the nose.
- In the reference side (13 left), the mouth is a small pout that stays roughly level with the forward chin.

**Change**
- Pull the lip mass back about 1/4 eye, so the lips sit at most about 1/10 eye ahead of the chin's front plane.
- Fill the under-nose notch by about 1/6 eye, so the line from nose base to upper lip is a shallow curve.

### Upper lids
**What is wrong**
- defects "eyeR left" and "eyeL side": the lid is a thin flat visor with a rectangular step or notch where it meets the eyeball at the inner front.
- 09 front, outer corners of both eyes (right eye most visible): the tapered ends break into 3-4 small crinkle ridges.
- The reference lid is one smooth heavy roll, about 1/3 eye thick, that wraps the eyeball.

**Change**
- Make the lid one roll, about 1/3 eye thick, all the way round to both corners, so the side profile is a rounded lip with no step.
- Close the notch: the lid underside must touch the eyeball along its whole edge.
- Smooth the tapered ends into a single taper with no ridges.

### Mouth
**What is wrong**
- 10 front and the defects mouth panels:
  - The lower lip is a thick horizontal sausage, about 1/3 eye tall.
  - It has two parallel hard rims (a doubled edge) and a ragged edge texture.
  - A deep dark V-cleft at the lip centre continues the philtrum slit into the upper lip.
  - The mouth corners end in pinched creases.
- 10 3/4: the lower lip stands out as a shelf with a sharp front edge.
- The reference mouth is a thin incised frown line. The lower lip is a barely raised soft swell, and the philtrum is a fine shallow line.

**Change**
- Lower lip:
  - Cut its height to about 1/6 eye.
  - Cut its projection to about 1/10 eye.
  - Make it one soft rounded swell with no second rim and no ragged edge.
- Make the philtrum a fine line about 1/20 eye deep that stops at the lip line, with no cleft into the lip.
- Make the mouth corners end in a small soft dimple, not a pinch crease.
- Keep the current height and frown curve. Both now pass on the numbers.

### Hair silhouette (side/back)
**What is wrong**
- 14 render:
  - Bare scalp shows between the strands at the back of the crown, roughly the centre third of the head width.
  - The back hair stops at about the top of the ears, so the lower back of the skull and a neck strip are bare down to the sweater.
- 08 side: the hair is a separate tuft behind the crown, over a bare back of the head.
- In the reference back (14 left), the hair is one dense dark mass with no scalp visible, reaching down to the collar between the ears.

**Change**
- Fill the bare crown area with at least two more staggered rows.
- Extend the back coverage down about 1.5 eye, to the collar line between the ears.
- Make the lowest strands hang down and slightly out, ending about 1/4 eye above the collar.
- In side view (08, 13), the back hair should continue the skull outline down to the ear bottoms, with no bare band.

### Hair strand character
**What is wrong**
- 08 and 11: the strands are thin twigs that fork into Y-branches, with small knob ends, like antlers.
- The reference strands are thicker clay ropes, about 1.5 times the current diameter, with a rough surface. They clump in twos and threes, bend once or twice, mostly don't fork, and end in blunt tapered tips.

**Change**
- Remove most of the forks: at most one fork in every 8 strands.
- Thicken the strands about 1.5x.
- Group the strands into clumps of 2-3 that touch at the root.
- Replace the knob ends with blunt tapers.
- In "back backq", a few short rods appear isolated in front of the scalp. Confirm that each one runs into the scalp. If one does not, remove it.

### Construction quality
**What is wrong**
- Lid notch and flap (defects "eyeR left").
- Crinkle ridges at the lid ends (09).
- Doubled, ragged lower-lip rim (10).
- Frayed, jagged edge round the thumbnail on both hands (16 front and 3/4).
- A dark slit or gap in the collar roll at the front right (18 front, right of the chin).

**Change**
- Fix each of these as a clean single surface. defects.md finds 0 head crumbs and 0 spikes, so these are shape faults, not mesh noise.

### Overall identity / expression
**What is wrong**
- The beak mouth and the creased cheeks make Arthur read older and sterner than the reference.
- On the body (11), the oversized head on a band sweater turns him into a bobble-head.
- The reference reads soft, droopy, sad and tired.

**Change**
- Fixed by the mouth, cheek, head-scale, shoulder and posture changes below. Nothing separate is needed.

### Overall proportions
**What is wrong**
- 11: the render ear span is about 370 px against the reference's 315, and the skull is about 240 px wide at brow level against about 200.
- 15 (same height): magenta shows outside the reference ears on both sides.
- So the head is about 1/7 too big for the body.
- The collar is about 40-50 px (about 1 eye) low, and the chin about 80 px low.

**Change**
- Scale the whole head (ears, hair and brows included) to 0.87 about the neck joint.
- Raise the neck joint and collar base by about 45 px (about 1 eye, 5% FH).
- Tilt the head up about 10° in the rig rest pose.
- Targets in 11:
  - chin at about 320-330
  - collar top at about 310-320
  - waistband unchanged at about 515
- Re-measure the ear span against 315 px.

### Shoulders & neck line
**What is wrong**
- 11, 14 and 15: the shoulder top is a level line at about 400 px from the collar out to the arm, with no trapezius slope.
- 15: cyan wedges between the ears and the shoulders show the reference shoulders rising from about 400 at the deltoid to about 320 at the collar.

**Change**
- Raise the sweater top at the collar by about 1 eye (45 px).
- Taper the rise to zero at the deltoid, giving a shoulder slope of about 25-30° from horizontal in front view.
- Keep the deltoid point where it is.
- Do this in the sweater body, not only the collar.

### Torso / sweater silhouette
**What is wrong**
- 11, 12, 14 and 18: chest and sleeves read as one horizontal tube from cuff to cuff.
- Visible sweater, chin to waistband, is about 135 px against the reference's 190.
- The hem is a hard rolled tube resting flush on the waistband.

**Change**
- Apply the ruling above:
  - Leave the hem height and the waistband in place.
  - Replace the rolled hem with a soft unrolled edge that overhangs the waistband by about 1/4 eye at the front and back.
  - Bulge the sides about 1/4 eye outward past the shorts at hip level.
- With the shoulder and head changes, visible sweater should reach about 185 px.
- Add a slight barrel to the chest in side view, about 1/4 eye more depth at mid-chest, so the torso reads as a mass rather than a shelf.

### Sweater collar
**What is wrong**
- 18 front: the roll is about 25 px tall against the reference's 55-60, and thin.
- 14 back: the collar is not visible, and the sweater back ends in a flat shelf below the ear bottoms, leaving the neck exposed.
- The reference collar is a thick, lumpy mock-turtleneck roll that rises at the back to the base of the hair.

**Change**
- Make the roll about 1 eye tall and about 1/2 eye thick.
- At the back, raise it about 1 eye above its current height, so it meets the lowest back hair with no neck showing in 14.
- Close the slit at the front right.

### Arms
**What is wrong**
- 15: a magenta band about 35 px wide runs along the outside of each arm and hand, and there are cyan gaps between the hands and the shorts. The arms hang too wide.
- 11 and 12: the elbows sit outside the torso line, so the arms read as hanging off the end of the shoulder tube.

**Change**
- Rotate each upper arm about 6-8° further toward the body in the rest pose. Targets:
  - The outer hand edge moves in about 35 px (about 1/7 hand).
  - The inner edge of each hand overlaps the shorts' side seam by about 1/4 hand, as in reference 11.
  - The elbows sit at the torso side line.
- Hand length is right: 260 px, about 26.5% FH, against the reference's 260. Fingertips are about 1/8 hand above the sock top; drop them about 30 px, to the sock top, as in the reference.

### Hands
**Hand size**
- Length now matches the reference, about 260 px. Width at the knuckles is about 190 px against the reference's 200-220.
- Do not scale again.

**What is wrong**
- 11 front: the four fingers are long, separate, evenly spread sausages, like a starfish.
- 14 back: they end in round balls.
- 16: the thumbnail has a frayed edge.
- The reference fingers are thick and stubby, held together and curled toward the palm. The tips are blunt and slightly flattened, and the gaps between fingers are closed.

**Change**
- Close the finger spread so neighbouring fingers touch along about their first half.
- Shorten the free part of each finger about 15% and thicken it about 10%. To keep the total hand length, lengthen the palm by the same amount.
- Curl the fingers about 20° more toward the palm.
- Flatten the fingertip balls into blunt pads, about 1/4 finger width flatter on the nail side.
- Clean the nail edge.

### Boots
**What is wrong**
- 17 side: the toe is long and low and tapers to a near point, with a long toe spring.
- The reference toe cap is round, high and bulbous, with a visible cap seam, and there is a distinct heel block.
- 17 front:
  - The laces are a short horizontal ladder bunched at the collar.
  - In side view they stand off the front edge as a chain of loops in the air.
  - The upper bulges wider at the welt than at the collar, like a puffy barrel.
- The sole is now about 1/7 of boot height, which is correct.

**Change**
- Shorten the toe about 1/2 eye. Raise the toe cap about 1/3 eye into a rounded dome, and add a cap seam.
- Reduce the toe spring by half.
- Add a heel block, about 1/7 boot height tall and set back from the sole edge.
- Lay the laces flat on the tongue, running from the collar to about 2/3 of the way to the toe, with 4-5 crossings. The bow sits at the collar, with no loops standing off the surface.
- Taper the upper so the collar is the same width as the welt or slightly narrower, with no lower bulge.

### Back view
**What is wrong**
- 14:
  - The sweater back is a flat, horizontal, cushion-like shelf.
  - A neck stalk is visible between the ears.
  - The back hair is short and patchy.
  - The fingers end in round balls, splayed.
  - The shorts back is right.

**Change**
- Covered by the shoulders, collar, back-hair and hands changes above.
- Also round the upper back about 1/4 eye outward at the shoulder blades in side view (see posture).

### Stance / posture
**What is wrong**
- 13: the render torso is upright, with the chest pushed forward.
- The reference has a rounded upper back, shoulders rolled forward, the head carried forward and tilted up (chin forward), and slightly soft knees.
- 11 and 14: the render feet are parallel. The reference toes splay outward.

**Change (rig rest pose)**
- Upper spine: flex forward about 10°.
- Shoulders: roll forward about 8°.
- Neck: forward about 5°.
- Head: tilt up about 10° (the same tilt as under Overall proportions).
- Knees: bend about 5°.
- Feet: turn out about 10° each.

## 3. Top 5 changes in priority order

1. **Head scale and posture.** Scale the head to 0.87 about the neck joint and raise the neck and collar base about 1 eye. Set the rest pose: head up 10°, upper spine forward 10°, shoulders rolled 8°, feet out 10°. This fixes most of the "band sweater" look and the bobble-head proportion.
2. **Sweater shape.** Give the shoulders a 25-30° slope from the collar to the deltoid. Make the collar about 1 eye tall and closed at the back. Replace the rolled hem with a soft overhang of about 1/4 eye over the waistband, plus a hip bulge. Do not move the waistband or the hem line.
3. **Mouth and side profile.** Make the lower lip a single soft swell, about 1/6 eye tall and 1/10 eye proud. Remove the cleft. Pull the lips back about 1/4 eye. Remove the cheek folds and diagonal crease.
4. **Hands and arms.** Move the arms in about 35 px each side and drop the fingertips to the sock top. Close and curl the fingers, and replace the ball tips with blunt pads. Do not rescale.
5. **Back hair, strands and boots.**
   - Fill the crown gap and extend the back hair down to the collar.
   - Strands: remove most forks, thicken 1.5x, clump.
   - Boots: round high toe cap, heel block, flat laces.

No percentages or scores are given, as the brief requires.
