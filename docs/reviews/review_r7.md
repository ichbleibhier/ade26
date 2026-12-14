# Arthur review, round 7 (head and body) — handoff round

All files in `renders/arthur/review_r7` were viewed against the reference images:

- 01-18, landmarks.json, defects_closeups.png, defects.md
- the new posed rest-pose sheets 19-22

01-18 are untextured clay, so they are judged on geometry. 19-22 are flat colour per material and are judged on stance, posture and skinning.

Units:

- **eye**: render eyeball diameter, about 45 px in 11.
- **FH**: figure height, about 980 px in 11.
- **hand**: reference hand length, about 260 px in 11.
- **Landmark residuals** are render minus reference, in reference-crop px (±2 px reference error).
- **Sole-referenced**: both figures in 11 stand on the same sole line (about 1030-1040).

## 1. Verdict table

### Head

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Skull / cranium shape | APPROVE | 04 dome and width inside the reference outline, apart from hair-mask noise. |
| Forehead | APPROVE | Tall smooth brow band with high brows (07/08). |
| Face length & lower face | APPROVE | Mouth and chin residuals all within 2.7 px (mouth centre -0.9/-0.4, corners -0.9/1.9 and -2.4/1.5, chin 2.6/-1.2). |
| Cheeks | REJECT | The folds are gone, but a deep groove now outlines a muzzle from the nose wings round to the jaw. |
| Jaw & chin | APPROVE | Chin forward and down as the owner directed; residual within 2.7 px. The small knob under it is listed under construction. |
| Side profile | REJECT | The lips still stand ahead of the chin, and a hard vertical ridge shows in profile (03, 07 side). |
| Eye size & placement | APPROVE | Residuals within 0.9 px. |
| Pupils & gaze | APPROVE | Residuals within 1.4 px. Upward, sideways tired gaze matches. |
| Upper lids | APPROVE | 09: one smooth constant-section roll from corner to corner. No beads, drips or notch. |
| Lower lids & bags | APPROVE | 09: one soft roll under each eye with one crease below, like the reference. The ladder and knob are gone. |
| Brows | APPROVE | Residuals within 2.7 px. Thick, dark, arched rope. |
| Nose (front) | APPROVE | Bulb size and position match (residual 1.4 / -2.3). |
| Nose (profile) | APPROVE | Long bulbous droop matches the reference side. |
| Mouth | REJECT | The lower lip is still a bulky shelf in 3/4, the corners end in deep pinches, and the philtrum ends in a drip-shaped bead. |
| Ears (shape) | APPROVE | Wider than tall, soft rim, as the owner directed. |
| Ears (placement) | APPROVE | ear_L within 1.8 px. The ear_R x offset comes from the turned reference and was not judged. |
| Hair silhouette (front) | APPROVE | 06 matches the reference spread: the render is a little wider right, the reference a little wider left. |
| Hair silhouette (side/back) | REJECT | Small: pale scalp patches still show inside the crown mass (14 static, clearer in 22 posed). |
| Hair strand character | APPROVE | Thicker clumped ropes, mostly unforked, with blunt ends (08, defects back panels). Clumps of 2-3 touching at the root read correctly as clumps. |
| Neck / attachment | APPROVE | In the unposed renders the jaw sits on the sweater and no stalk shows. The posed neck exposure is listed under collar and stance. |
| Construction quality | REJECT | Drip bead on the philtrum, pinch creases at the mouth corners, a round knob under the chin, ragged collar lip. |
| Overall identity / expression | REJECT | Eyes, lids and brows now read right. The muzzle groove and the forward lips still make the lower face read as an animal snout, not the reference's flat, sad, pursed mouth. |

### Body

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Overall proportions | APPROVE | Ear span matches. Sole-referenced, waistband, shorts hem, sock top and fingertips match within about 10-15 px. The face sits about 25-30 px lower against the ears because the reference head is tilted up, and the rest pose handles that. |
| Shoulders & neck line | REJECT | Now one curve, but overcorrected: narrow and steep, a pear shape. 15 shows cyan about 20-30 px wide along the whole slope. |
| Torso / sweater silhouette | APPROVE | 18: thin unrolled hem overhangs the waistband top, the chest reads as a soft barrel, and the back rises to the hair. |
| Sweater collar | REJECT | The back is good, but at the front there is almost no collar, and in the posed view the neck shows and the collar pokes through the chin. |
| Sleeves & cuffs | APPROVE | Thick roll cuff tight to the forearm (11, 12, 18). |
| Suspenders & buckles | APPROVE | They lie on the sweater, adjusters on the chest, clips at the waistband, parallel down the back. |
| Shorts (shape, waist height, length) | APPROVE | Sole-referenced waistband about 500 vs 490, hem about 780 vs 780. |
| Arms (length, curve, resting pose) | REJECT | The hands now overlap the shorts' side seam, but the whole arm and cuff line is about 25-30 px too narrow each side (15; cuff span 540 vs 595 px in 11). |
| Hands | REJECT | A stray finger still sticks out backward in side and 3/4. The back view still shows a row of ball tips. The hands are about 1/4 narrower than the reference. |
| Legs & knees | APPROVE | Length and spacing match. |
| Socks | APPROVE | Short turned band at the right height (static). The posed poke-through is listed under stance and skinning. |
| Boots | REJECT | Small: the laces now lie flat but cross only to about mid-throat, with ragged edges. |
| Back view | REJECT | The sweater and shorts back are right. Only the ball fingertips and the scalp patches remain (see hands and hair). |
| Stance / posture (19-22) | REJECT | Rounded back and up-tilted head are now present. The feet are still parallel and the belly juts. The hands rest behind or inside the legs. There are skinning faults. |

## Measurements behind the flagged points

| Point | Reference | Render | Verdict |
|---|---|---|---|
| Eyes (11, sole-referenced) | about 182 | about 215 | |
| Chin | about 300 | about 328 | |
| Ear centre | about 255 | about 260 | Ears match, so the face/ear difference is the reference's head tilt, not head height |
| Cuff outer span | about 595 | about 540 | |
| 15 overlay | | cyan band about 20-30 px wide along both shoulder slopes and outer arms | |
| Fingertips | about 865 (about 20 px below sock top about 845) | about 866 (about 10 px below sock top about 856) | Close enough; approved |
| Hand width at the knuckles | about 200-220 | about 150-160 | About 1/4 narrower |
| Hand overlap of the shorts side | about 70 px | about 70 px | Matches |

## Skinning faults in the posed sheets (19-22)

1. **Collar through the chin.**
   - 19 and 20: a yellow sweater patch shows on the lower chin/jaw (19 at about x 930-990, y 335-360; 20 at about x 930-965, y 335-355).
   - The collar front stays put when the head tilts up and forward, so it pokes through the jaw. Skin-coloured neck shows above it, about 1 eye tall.
2. **Leg through the socks.**
   - 19: skin-coloured specks show through both sock bands (about x 855 and x 1100, y 855).
   - The leg surface passes through the sock, or the sock is weighted differently from the shin.
3. **Hands into the legs.**
   - 21: the hand curls back behind and into the leg, and the fingertips cut into the sock and boot-collar area (about x 470-610, y 790-870).
   - 20: the far hand shows a notch where the shorts leg cuts into the palm (about x 960-1010, y 790-860).
4. **Scalp through the hair.**
   - 21 and 22: pale scalp patches show through the crown hair.
   - This is mostly a hair-coverage gap, made more visible by the flat colour.

## 2. Rejects: what is wrong and exactly what to change

### Cheeks
**What is wrong**
- 07, 08 and 01 front: a continuous groove, about 1/8 eye deep, runs from each nose wing round the mouth to the jaw.
- The cheeks bulge as two round pads either side of it, so the lower face reads as a snout or muzzle.
- The reference cheeks are broad and almost flat to the jaw line, with only a faint nasolabial shadow.

**Change**
- Reduce the groove to a soft valley about 1/20 eye deep that fades out halfway between the nose wing and the mouth corner. It must not reach the jaw.
- Flatten the front of each cheek pad about 1/8 eye, so the face sides read as near-vertical planes from the cheekbone to the jaw in front view.

### Side profile
**What is wrong**
- 03 and 07 side:
  - The lip mass still projects about 1/4 eye ahead of the chin's front plane.
  - A hard vertical ridge runs from the nose base to the mouth corner. It is the side of the muzzle groove, seen as an edge.

**Change**
- Pull the lips back about 1/6 eye, so the lip front is at most 1/10 eye ahead of the chin.
- Remove the ridge by softening the groove as above. The profile should run in one smooth curve from nose base to chin.

### Mouth
**What is wrong**
- 10 front and 3/4:
  - The lower lip is still a full swell about 1/4 eye tall that stands out as a shelf in 3/4.
  - Each mouth corner ends in a deep, dark pinch crease.
  - The philtrum ends in a drip-shaped bead just above the lip.
- The reference has a thin incised frown line, a barely raised lower lip, a fine shallow philtrum and soft corners.

**Change**
- Lower lip: reduce it to about 1/6 eye tall and 1/10 eye proud, blending into the chin with no lower edge line.
- Corners: replace the pinches with a shallow dimple about 1/20 eye deep.
- Philtrum: make it a fine line of constant depth, about 1/20 eye, that stops about 1/8 eye above the lip line with no bead.

### Hair silhouette (side/back)
**What is wrong**
- 14 (around the crown centre) and 22: pale scalp patches about 1/3 eye across show through the crown hair.

**Change**
- Add 4-6 more strands rooted in the crown patch, pointing up and back.
- Check 22 shows no scalp inside the hair mass.

### Construction quality
**What is wrong**
- The philtrum bead (10).
- The mouth-corner pinches (10).
- A round knob, about 1/5 eye across, under the chin at the front (01 render, about x 1230, y 462; 04 notch at the chin bottom).
- A ragged lower lip on the front collar ring (02).

**Change**
- Remove the knob. If it is meant as a collar button, place it on the collar roll, visibly separate from the chin.
- Fix the other three as described under mouth and collar.

### Overall identity / expression
**What is wrong**
- The muzzle groove and the forward lips are the last things that make the face read differently from the reference.

**Change**
- Covered by the cheek, side-profile and mouth changes. Nothing separate is needed.

### Shoulders & neck line
**What is wrong**
- 11 and 15: the shoulder line now runs in one curve, but it is too low and too narrow.
- 15 shows cyan about 20-30 px wide along the whole slope from the ears to the deltoid.
- In 11 the sweater reads as a pear, narrow at the neck and wide at the cuffs. The reference is a broad barrel.

**Change**
- Raise the deltoid point about 20 px (about 1/2 eye) and move it out about 20 px each side.
- Keep the collar end where it is and keep the single curve.
- Target slope about 20-25° from horizontal, not steeper.

### Sweater collar
**What is wrong**
- 01 and 11 front: no visible roll. The chin sits straight on the sweater with only a dark crease and the knob.
- 02: a thin ragged lip at the front of the ring.
- 03 and 13 side: the back roll is tall and right.
- 19 and 20 posed: the front collar does not follow the head, so the neck shows and the collar pokes through the chin.

**Change**
- Make the front and side roll about 1 eye tall and 1/2 eye thick, continuous with the back roll. The chin should rest just inside its top edge in the unposed front view.
- Skin the collar's front and upper ring to the neck/head bone, with a partial weight of about 0.5 to the chest. With the head tilted up 10° and the neck forward 5°, the roll should follow, stay under the jaw, and cover the neck.
- Remove the ragged lip.

### Arms
**What is wrong**
- 15: cyan about 25-30 px wide runs along both outer arms.
- 11: cuff span is about 540 px against the reference's 595.
- The hand overlap of the shorts side seam is now correct, about 70 px.

**Change**
- Widen the arm line without moving the hands: rotate the upper arms out about 4° and bring the forearms back in by about the same angle at the elbow.
- Targets: the elbows and cuffs move out about 25 px each side, the hands keep their current overlap and fingertip height, and the forearms angle in toward the hands as in reference 11.

### Hands
**What is wrong**
- 12 (3/4, near hand, about x 600-650, y 805-830) and 13 side (about x 505-560, y 805-850): one finger still sticks out on its own, now pointing backward toward the leg.
- 14 back: the curled fingertips still read as a row of separate round balls.
- 11: hand width at the knuckles is about 150-160 px against the reference's 200-220.
- 11: the thumb is a short stub with a round nail facing forward, like a button. The reference thumb is long and lies along the index finger.

**Change**
- Curl the stray finger in line with the others. All four fingertips should end within 1/10 hand of each other.
- From the back, flatten the fingertip pads into one continuous blunt edge: pads touching, no separate spheres.
- Widen the palm and fingers together about 20%, keeping the length.
- Lengthen the thumb about 1/3 and lay it along the index finger, with its nail at the tip facing forward and slightly inward.

### Boots
**What is wrong**
- 17 front: the flat crossings reach only about mid-throat, and their edges are ragged.
- The toe, welt and heel are right.

**Change**
- Add 1-2 more crossings so the lacing reaches about 2/3 of the way to the toe cap.
- Clean the lace tube to a constant round section.

### Back view
**What is wrong**
- 14: the sweater, suspenders and shorts are right. What remains is the ball fingertips and the crown scalp patches.

**Change**
- Covered by the hands and hair changes. Nothing separate is needed.

### Stance / posture (19-22)
**What is right now**
- 21: the upper back is rounded.
- The head is forward and tilted up, with the chin leading, as in the reference.

**What is wrong**
1. 19 and 22: the feet are still parallel. The reference toes turn out.
2. 21: the belly pushes forward about 1/3 eye more than the reference, so the profile reads pot-bellied, not round-shouldered.
3. 21: the hands hang behind the leg line and curl back into the sock. In the reference side, the fist hangs in front of the thigh, with the forearm angled slightly forward.
4. The skinning faults listed above: collar through the chin, leg through the socks, hands into the legs.

**Change (rig rest pose and weights)**
- Feet: turn out about 10° each, about the ankle.
- Spine: reduce the lower-spine (lumbar) extension so the belly comes back about 1/3 eye. Keep the upper-spine forward flex of about 10°.
- Arms: flex the shoulder forward about 10° and the elbow about 10°, so the hand hangs in front of the thigh. Fingertips stay about 20 px below the sock top, clear of the leg, with no intersection.
- Collar: weights as under Sweater collar.
- Socks: give the sock the same weights as the shin, or push the sock out about 1/20 eye, so no skin shows through.
- Re-render 19-22 and check each fault is gone.

## 3. Top 5 changes in priority order

1. **Lower face.**
   - Soften the muzzle groove to a faint valley and flatten the cheek pads about 1/8 eye.
   - Pull the lips back about 1/6 eye.
   - Make the lower lip about 1/6 eye tall and 1/10 eye proud.
   - Replace the corner pinches with dimples, make the philtrum a fine line with no bead, and remove the chin knob.
2. **Posed-figure skinning.**
   - Weight the collar to the neck and head so it follows the tilt and covers the neck.
   - Stop the leg showing through the socks.
   - Keep the hands clear of the legs.
3. **Front collar.** A roll about 1 eye tall and 1/2 eye thick, continuous with the back, with the chin resting just inside it.
4. **Shoulders and arms.**
   - Raise and widen the deltoids about 20 px each, for a slope of 20-25°.
   - Move the elbows and cuffs out about 25 px each side while the hands keep their overlap and height.
5. **Hands and stance.**
   - Hands: tuck in the stray finger, merge the back-view fingertip balls into one edge, widen the hands about 20%, and lengthen the thumb along the index.
   - Rest pose: feet out 10°, belly back about 1/3 eye, hands hanging in front of the thighs.
   - Also: crown scalp patches, and 1-2 more lace crossings.

No percentages or scores are given, as the brief requires.
