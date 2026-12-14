# Arthur review, round 6 (head and body)

All files in `renders/arthur/review_r6` (01-18, landmarks.json, defects_closeups.png, defects.md) were viewed against the reference images. The renders are untextured clay, so this review judges geometry only. Images are cited by number.

Units:

- **eye**: render eyeball diameter, about 45 px in 11 after the head scale.
- **FH**: figure height, about 980 px in 11/12/14.
- **hand**: reference hand length, about 260 px in 11.
- **Landmark residuals** are render minus reference, in reference-crop px (±2 px reference error).
- **"Sole-referenced"**: both figures in 11 stand on the same sole line (about 1040), so heights below compare directly.

## 1. Verdict table

### Head

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Skull / cranium shape | APPROVE | 04 dome and width sit inside the reference outline, apart from hair-mask noise. |
| Forehead | APPROVE | Tall smooth brow band with high brows (07/08). |
| Face length & lower face | APPROVE | Mouth and chin residuals are all within 2.9 px (mouth centre -1.4/0.0, corners -0.7/2.4 and -2.4/1.9, chin 2.9/-2.3). |
| Cheeks | REJECT | The pads are gone, but the marionette folds are still there. |
| Jaw & chin | APPROVE | The chin projects forward and down as the owner directed. Its residual is within 3 px. |
| Side profile | REJECT | The lips are still a beak ahead of the chin (03, 07 side). |
| Eye size & placement | APPROVE | Eye residuals are within 1 px. |
| Pupils & gaze | APPROVE | Pupil residuals are within 1.6 px. The upward, sideways gaze matches. |
| Upper lids | REJECT | The notch is gone, but the lid roll is now lumpy and beaded with drips along its lower edge. |
| Lower lids & bags | REJECT (reopened) | The bags have turned into a ladder of 2-3 stacked horizontal ridges beside the nose, plus a knob on the cheek. |
| Brows | APPROVE | Residuals within 2.3 px. Thick, dark, arched rope. |
| Nose (front) | APPROVE | Bulb size and position match (residual 1.5 / -1.6). |
| Nose (profile) | APPROVE | Long bulbous droop matches the reference side. |
| Mouth | REJECT | The lower lip is still a thick sausage shelf with a rim line and a notch at the corner. |
| Ears (shape) | APPROVE | Wider than tall, soft rim, as the owner directed. |
| Ears (placement) | APPROVE | ear_L is within 2 px. The ear_R x offset comes from the turned reference and was not judged. |
| Hair silhouette (front) | APPROVE | 06 matches the reference spread. The render reaches a little further right, the reference a little further left; acceptable. |
| Hair silhouette (side/back) | REJECT | Improved: it now reaches the collar. A vertical strip of scalp still shows at the back centre (14). |
| Hair strand character | REJECT | Better: thicker and clumped. The back still has many Y-forks and ball ends (defects back panels). |
| Neck / attachment | APPROVE | Dressed, the chin sits in the collar in front and the back collar meets the hair. No stalk shows in 11/13/14. |
| Construction quality | REJECT | Beaded lid edge, ladder ridges and cheek knob, lip-corner notch, frilled collar edge. |
| Overall identity / expression | REJECT | The ridged, folded face and beak mouth still read old and stern, not soft, droopy and sad. |

### Body

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Overall proportions | REJECT | The head is now the right size (ear span 320 vs 315 px), but it sits about 1 eye low. |
| Shoulders & neck line | REJECT | Now a squared block, about 35-40 px too wide each side, with a flat top and no slope. |
| Torso / sweater silhouette | REJECT | The hem is still a rounded roll sitting flush on the waistband. No overhang, no hip bulge. |
| Sweater collar | REJECT | The back is fixed. The front is still a thin ring about 30 px tall, against the reference's 55-60, with a thin frilled lower lip. |
| Sleeves & cuffs | APPROVE | Thick roll cuff tight to the forearm at the sleeve end (12, 13). |
| Suspenders & buckles | APPROVE | They lie on the sweater, the adjusters sit on the chest, and they run parallel down the back. |
| Shorts (shape, waist height, length) | APPROVE | Sole-referenced, the waistband is about 500 vs 490 and the hem about 780 vs 780. |
| Arms (length, curve, resting pose) | REJECT | The hands still sit about 20-25 px too far out (15). Their inner edges touch the shorts seam but do not overlap it. |
| Hands | REJECT | The front is better, but one finger per hand juts sideways toward the leg. The back still shows a row of ball tips. |
| Legs & knees | APPROVE | Length and spacing match (11, 15). |
| Socks | APPROVE | Short turned band at the right height. Rib and slouch are left to materials. |
| Boots | REJECT | The toe cap, welt and heel block are now right. The laces still crowd the top in a ladder, and in side view they stand off the boot as loops. |
| Back view | REJECT | Square slab sweater back with a rolled bottom edge, a scalp strip, ball fingertips (14). |
| Stance / posture | REJECT | Unchanged: upright, chest out, feet parallel. |

## Measurements behind the flagged points (11 and 15, sole-referenced, px of about 980 FH)

| Point | Reference | Render | Verdict |
|---|---|---|---|
| Chin | about 300 | about 345 | Head sits about 45 px (1 eye) low |
| Collar top | about 310 | about 335 | |
| Ear span | 315 | 320 | Head scale is now right |
| Shoulder width at the deltoid line (y about 400) | about 515 | about 590 | 35-40 px too wide each side |
| Shoulder top | about 320 at the collar, sloping to about 400 at the deltoid | flat at about 375 from collar to corner | 15: magenta blocks at both shoulder corners, cyan wedges between ears and shoulders |
| Sweater hem / waistband | about 490 | about 500 | |
| Hem overhang over the waistband | sweater edge covers the waistband top | 0: the whole waistband and the clip tops show below a rounded hem roll (18 front and back) | |
| Hip bulge past the shorts | present | 0 (15 and 18) | |
| Shorts hem | about 780 | about 780 | |
| Sock top | about 845 | about 855 | |
| Fingertips | about 865, so about 20 px **below** the sock top | about 840, so about 15 px **above** the sock top | Hands need to drop about 35 px |

The lane thought the fingertips might now hang below the sock top. They do not: they are about 15 px above it, and the reference fingertips are about 20 px below.

Hand overlap of the shorts: the reference hand's inner edge overlaps the shorts side about 70 px (about 1/4 hand). The render hand's inner edge just touches it.

## 2. Rejects: what is wrong and exactly what to change

### Cheeks
**What is wrong**
- 07 front and 10 front: a vertical fold still runs from each mouth corner to the jaw (strongest on the render's right).
- A squared jowl corner still shows below the ears.

**Change**
- Remove both marionette folds so the surface is continuous from the mouth corner to the jaw edge.
- Round the jowl corners out about 1/6 eye, giving one continuous U in front view.

### Lower lids & bags (reopened)
**What is wrong**
- 07, 09 and defects "eyeR front": under each eye beside the nose, the bag is now 2-3 stacked horizontal ledges like ladder rungs.
- defects "eyeR left" and "eyeL side": a round knob sits on the cheek below the eye, about 1/4 eye across.
- The reference has one soft bag roll under the lid and one faint crease below it.

**Change**
- Replace the ledges with a single soft roll about 1/4 eye tall, running the full width under each eye.
- Add one shallow crease about 1/4 eye below that roll.
- Delete the knob.

### Side profile
**What is wrong**
- 03 and 07 side: the lower lip still points forward about 1/4-1/3 eye ahead of the chin plane, with a deep scoop between nose and lip.

**Change**
- Pull the lower lip back a further 1/5 eye, so it sits at most 1/10 eye ahead of the chin.
- Fill the scoop under the nose about 1/6 eye.

### Upper lids
**What is wrong**
- 07 and 09 front: the lid roll has 2-3 bead lumps along its top.
- defects "eyeR left": the lower edge of the lid is wavy, with small drips hanging onto the eyeball.

**Change**
- Make the lid one smooth tube about 1/3 eye thick, with a constant cross-section from corner to corner.
- Give it a single clean lower edge resting on the eyeball, and no beads.

### Mouth
**What is wrong**
- 10 front and 3/4:
  - The lower lip is still a thick horizontal sausage about 1/3 eye tall.
  - It has a rim line along its front.
  - There is a small notch or slit at the render's right corner.
  - The philtrum line still runs down into the upper-lip edge.

**Change**
- Lower lip:
  - Reduce its height to about 1/6 eye.
  - Reduce its projection to about 1/10 eye.
  - Remove the rim line and close the corner notch.
- Stop the philtrum about 1/8 eye above the lip line.

### Hair silhouette (side/back)
**What is wrong**
- 14: a vertical strip of bare scalp, about 1/2 eye wide, shows at the back centre from the crown down about 1.5 eye.

**Change**
- Add one row of 3-4 strands rooted along that strip, hanging down.

### Hair strand character
**What is wrong**
- defects "back back" and "back backq": the back strands still fork in Y-shapes, and many end in round balls.
- The front strands (08) are acceptable.

**Change**
- In the back hair, cut the forks to at most 1 in 8 strands.
- Replace the ball ends with blunt tapers.

### Construction quality
**What is wrong**
- Beaded lid and drips (09, defects eye panels).
- Ladder ridges and the cheek knob.
- Lip-corner notch (10).
- A thin frilled flange along the lower edge of the collar ring (01, 02 render: wavy lip under the collar).

**Change**
- Rebuild each as one clean surface. defects.md finds 0 head crumbs and 0 spikes, so these are shape faults.

### Overall identity / expression
**What is wrong**
- The ladder bags, folds and beak lip keep the face reading stern and old.

**Change**
- None separately. The cheek, bag, lid and mouth fixes cover it.

### Overall proportions
**What is wrong**
- 11, sole-referenced: the waistband, shorts hem, sock top and soles all match. The chin is about 45 px (about 1 eye) low (345 vs 300), so the upper torso reads short.
- The collar rose last round, but the head did not rise with it, so the chin sank into the collar.

**Change**
- Raise the neck pivot, together with the head, ears, hair and the collar opening, by about 45 px (1 eye, about 4.5% FH).
- Targets in 11:
  - chin about 300-305
  - collar top about 310
  - waistband unchanged at about 500
- Visible sweater from chin to waistband then becomes about 195 px, against the reference's 190.

### Shoulders & neck line
**What is wrong**
- 11, 14 and 15: the sweater top is a flat shelf at about 375 from the collar to a square corner.
- The deltoid width is about 590 px against about 515, so it is 35-40 px too wide each side.
- 15 shows magenta blocks at both shoulder corners and cyan wedges between the ears and the shoulders.

**Change**
- Keep the collar end where the head raise puts it, about 310.
- Drop the outer shoulder corner about 40 px (about 1 eye), to about 410.
- Pull the deltoid in about 35 px each side.
- Round the corner to a radius of about 1.5 eye.
- The shoulder line should run in one curve from the collar down at about 25-30°.
- This also lowers the hands about 35-40 px (see Arms).

### Torso / sweater silhouette
**What is wrong**
- 18 front and back: the hem is still a rounded roll, a raised bulge along the edge, sitting exactly on the waistband.
- The whole waistband and the clip tops show below it. No hip bulge appears in 15 or 18.

**Change**
- Make the hem edge thin, about 1/6 eye, with no roll.
- Let it hang about 12 px (1/4 eye) over the waistband at front and back, covering the waistband's top edge and the upper half of each clip.
- Push the sides out about 12 px past the shorts at hip height, tapering to zero at the front centre.

### Sweater collar
**What is wrong**
- 01, 02 and 18 front: in front, the collar is still a thin ring about 30 px tall under the chin, with a frilled lower lip. The reference is about 55-60 px.
- The back (13, 14) is now correct.

**Change**
- Make the front and side collar a lumpy roll about 1 eye tall and 1/2 eye thick, continuous with the back.
- Remove the frilled flange.
- After the head raise, the chin should rest just inside the top of the roll.

### Arms
**What is wrong**
- 15: magenta still runs about 20-25 px wide along the outside of each hand.
- In 11, the inner hand edges just touch the shorts' side seam; the reference overlaps it by about 1/4 hand.

**Change**
- Rotate the upper arms a further 4-5° inward, so the inner edge of each hand overlaps the shorts' side seam by about 1/4 hand (about 65 px).
- The shoulder-corner drop above lowers the hands about 35-40 px. Target fingertips about 20 px below the sock top, as in the reference.
- Do not lengthen the arms.

### Hands
**What is wrong**
- 11 and 12 front: the fingers now close and curl, but one finger on each hand sticks out straight sideways toward the leg, about 1/3 hand long (11 at about x 880 and x 1160, y 800-840).
- 14 back: the curled fingertips show as a row of separate round balls.
- The reference shows a smooth, blunt mitten edge from behind.
- The thumbnail is clean now. Size is still right (length about 260 px).

**Change**
- Curl the stray finger in with the others, so all four sit side by side and touch.
- Merge the fingertip balls into flattened pads that touch each other, so the back view shows one wavy edge, not separate spheres.

### Boots
**What is wrong**
- 17 front: the laces are still a short ladder at the top, crossing only in the upper half of the throat.
- 17 side and 13: the lace loops stand off the front edge of the boot, like a chain in the air.
- The toe dome, welt and heel block are right.

**Change**
- Run the lacing from the collar down to about 2/3 of the way to the toe cap, with 4-5 crossings spaced evenly.
- Press every crossing and the bow flat onto the tongue, at most 1/10 eye proud.

### Back view
**What is wrong**
- 14:
  - The sweater back is a square slab with a rolled bottom edge.
  - A scalp strip shows.
  - The fingertips show as balls.

**Change**
- Covered by the shoulder, hem, back-hair and hand changes above.
- Also round the upper back about 1/4 eye outward at the shoulder blades (see posture).

### Stance / posture
**What is wrong**
- 13: the torso is upright with the chest pushed forward.
- 11 and 14: the feet are parallel.
- The round-5 rest-pose targets have not been applied yet.
- The reference has a rounded upper back, rolled shoulders, the chin pushed forward and up, soft knees and splayed toes.

**Change (rig rest pose, as before)**
- Upper spine: flex forward about 10°.
- Shoulders: roll forward about 8°.
- Neck: forward about 5°.
- Head: tilt up about 10°.
- Knees: bend about 5°.
- Feet: turn out about 10° each.

## 3. Top 5 changes in priority order

1. **Head height and shoulders.**
   - Raise the neck pivot (head, ears, hair) and the collar opening about 45 px (1 eye), with the waistband fixed.
   - Drop the shoulder corners about 40 px and pull them in about 35 px each side, rounded into one slope of about 25-30° from the collar.
   - This gives the sweater the reference's height and shape, and lowers the hands toward the right height.
2. **Face cleanup.**
   - Replace the ladder bags with one soft roll and one crease, and delete the cheek knob.
   - Remove the marionette folds.
   - Make the upper lid one smooth bead-free tube.
   - Make the lower lip about 1/6 eye tall and about 1/10 eye proud, with no rim and no corner notch.
   - Pull the lower lip back a further 1/5 eye.
3. **Sweater hem and collar.**
   - Thin, unrolled hem hanging about 1/4 eye over the waistband, with about 1/4 eye hip bulges.
   - Front collar about 1 eye tall and lumpy, without the frilled flange.
4. **Arms and hands.**
   - Bring the hands in until they overlap the shorts' side seam by about 1/4 hand.
   - Target fingertips about 20 px below the sock top.
   - Tuck the stray finger in, and merge the ball tips into a mitten edge.
5. **Posture and finishing.**
   - Apply the rest pose: spine 10°, shoulders 8°, head up 10°, knees 5°, feet out 10°.
   - Lay the laces flat down to 2/3 of the throat.
   - Fill the back scalp strip, and remove the back-hair forks and ball ends.

No percentages or scores are given, as the brief requires.
