# Arthur review, round 8 (head and body)

All files in `renders/arthur/review_r8` were viewed against the reference images: 01-22, landmarks.json, defects_closeups.png and defects.md.

- 01-18 are untextured clay and are judged on geometry.
- 19-22 are the rigged rest pose in flat colour and are judged on stance and skinning.

Units:

- **eye**: render eyeball diameter, about 45 px in 11.
- **FH**: figure height, about 980 px in 11/19.
- **hand**: reference hand length, about 260 px.
- **Landmark residuals**: render minus reference, in reference-crop px (±2 px reference error).

## 1. Verdict table

### Head

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Skull / cranium shape | APPROVE | 04 dome and width inside the reference outline, apart from hair-mask noise. |
| Forehead | APPROVE | Tall smooth brow band with high brows. |
| Face length & lower face | APPROVE | Mouth and chin residuals all within 2.4 px (mouth centre -0.7/-0.5, corners -0.8/1.7 and -2.3/1.6, chin 2.4/-0.9). |
| Cheeks | REJECT | A U-shaped groove still runs from the nose wings round the mouth to the jaw corners, so the lower face reads as a separate muzzle block. |
| Jaw & chin | APPROVE | The chin sits low and forward inside the jaw line, as the owner directed. The knob under it is gone. |
| Side profile | APPROVE | 03/07: one plane from nose base down and forward to a small pouted mouth and chin, matching the reference side. The cheek-edge ridge is listed under cheeks. |
| Eye size & placement | APPROVE | Residuals within 0.9 px. |
| Pupils & gaze | APPROVE | Residuals within 1.4 px. Tired, upward, sideways gaze. |
| Upper lids | APPROVE | 09: one smooth heavy roll, constant section. |
| Lower lids & bags | APPROVE | 09: one soft roll and one crease. |
| Brows | APPROVE | Residuals within 2.7 px. Thick, dark, arched rope. |
| Nose (front) | APPROVE | Bulb size and position match (residual 1.3 / -2.4). |
| Nose (profile) | APPROVE | Long bulbous droop matches. |
| Mouth | REJECT | The crease is now a double-edged slot with fine horizontal striations, not a single incised frown line. |
| Ears (shape) | APPROVE | Wider than tall, soft rim, as the owner directed. |
| Ears (placement) | APPROVE | ear_L within 2 px. The ear_R x offset comes from the turned reference. |
| Hair silhouette (front) | APPROVE | 06 spread matches the reference. |
| Hair silhouette (side/back) | REJECT | Pale scalp still shows through the crown and back centre (14 static; 22 posed, clearly). |
| Hair strand character | APPROVE | Clumped blunt ropes with few forks (08, defects back panels). |
| Neck / attachment | APPROVE | The new front collar roll sits under the jaw in 01, 02, 11 and 18. The posed collar no longer cuts the chin (19, 20). |
| Construction quality | REJECT | Horizontal striation ridges inside the mouth crease (10, defects mouth panels). |
| Overall identity / expression | REJECT | Close now, but the muzzle groove still separates the lower face from the cheeks. |

### Body

| Row | Verdict | Reason (one line for approvals) |
|---|---|---|
| Overall proportions | APPROVE | Head size, waistband, shorts hem, sock top and fingertips match sole-referenced within about 10-15 px (11). |
| Shoulders & neck line | APPROVE | 11 and 12: a broad rounded barrel from the collar to the deltoids. 15 differences are under about 20 px and partly come from the taller render hair in the normalisation. |
| Torso / sweater silhouette | APPROVE | 18: soft barrel chest, thin hem over the waistband top. |
| Sweater collar | APPROVE | 01, 02, 11 and 18: a lumpy mock-turtleneck roll about 1 eye tall at the front, continuous with the tall back roll, chin resting in it. |
| Sleeves & cuffs | APPROVE | Thick roll cuffs tight to the forearm. |
| Suspenders & buckles | APPROVE | They lie on the sweater, adjusters on the chest, clips at the waistband, parallel down the back. |
| Shorts | APPROVE | Waistband about 500 vs 490, hem about 780 vs 780. |
| Arms | APPROVE | 11: cuff span about 575 vs 595 px. The hands overlap the shorts' side seam as in the reference. |
| Hands | APPROVE | 11 and 12: wide fists with all fingers on one curl, thumb along the index, merged tip edge. Fingertips at the sock top (11, 12). The back view (14) is still slightly knuckly but reads as one mass. |
| Legs & knees | APPROVE | Length and spacing match. |
| Socks | APPROVE | Right height. No skin shows through in 19-22. |
| Boots | APPROVE | Domed toe cap, welt, heel block. 5 flat crossings running down the throat. The remaining unevenness is at voxel scale and leaves the shape unchanged. |
| Back view | APPROVE | 14: sweater, suspenders, shorts, sleeves and boots match the reference back. The scalp patches are tracked under hair. |
| Stance / posture (19-22) | REJECT | Feet, rounded back and head tilt are right. The belly still juts, the hands now hang too high, and there are two new poke-throughs. |

**Feet turn-out:** the boots turn out about 26-27° in total. That is not too much. The reference front shows about 10-15° per foot, and 19 and 22 read the same. Keep it.

## 2. Rejects: what is wrong and exactly what to change

### Cheeks
**What is wrong**
- 01, 02, 05 (render), 07 and 08:
  - A continuous groove runs from each nose wing down round the mouth to the jaw corner, forming a U that outlines the lower face as a separate block.
  - It is clearest in 3/4 (02, 07): a dark line from under the nose to the jaw.
  - In profile (07 side) it shows as a pair of vertical ridges, about x 1900-1930, y 540-650.
- In the reference, the cheeks run into the mouth area with only a faint nasolabial shadow above the mouth corners. Nothing reaches the jaw.

**Change**
- Fill the groove so the cheek surface continues smoothly into the lower face.
- Keep only a soft valley about 1/20 eye deep, from the nose wing to about halfway down to the mouth corner. Fade it to zero there.
- No line below the mouth-corner level.
- In profile, the cheek to mouth area should be one smooth surface with no ridge.

### Mouth
**What is wrong**
- 10 front and 3/4, and the defects mouth panels: the mouth is a long slot with a raised edge above and below, like two pressed lips. The slot is filled with 3-4 fine horizontal ridges along its length.
- The reference is a single incised line: slightly arched, frowning, with corners turning down, and only a soft swell below.

**Change**
- Replace the slot with one incised line about 1/20 eye deep and about 1/30 eye wide.
- Arch it so the centre sits about 1/10 eye above the corners. Keep the current corner positions; their residuals pass.
- Remove the upper raised edge. Keep a soft lower swell about 1/10 eye high.
- Remove the striations. If they are voxel stepping, raise the local resolution or smooth along the crease.

### Hair silhouette (side/back)
**What is wrong**
- 14 static (about x 905-960, y 150-250) and clearly in 22 posed (about x 900-1000, y 150-230): pale scalp still shows between the strands at the crown and back centre.
- Adding single strands has not closed it. The reference hair reads as a solid dark mat at the roots.

**Change**
- Add a hair-coloured scalp mat under the strands: a sculpted cap about 1/10 eye thick, in hair material, covering the crown, back and sides down to the back hairline.
- Roots should sit in the cap. No skin colour should show anywhere inside the hair outline in 14 or 22.

### Construction quality
**What is wrong**
- The mouth-crease striations (10). defects.md shows 0 head crumbs, 0 spikes and 0 eye gaps. Nothing else was found on the head.

**Change**
- Covered under mouth.

### Overall identity / expression
**What is wrong**
- The muzzle groove is the last thing that makes the face differ from the reference.

**Change**
- Covered under cheeks.

### Stance / posture (19-22)
**What is right**
- Feet turned out about 13° each.
- Rounded upper back (21).
- Head forward and tilted up (21).
- Collar no longer cuts the chin.
- No skin through the socks.

**What is wrong**
1. **Belly.** 21: the sweater front still bulges about 30 px (about 2/3 eye) past the line from the collar to the shorts front. The reference bulges about 15 px.
2. **Hands too high.** The 10° shoulder and elbow flex lifted the hands.
   - 19: fingertips at about y 800, about 60 px **above** the sock top (about 860). The reference is about 20 px below.
   - 21: the hand bottom is at about y 780, against the reference fist bottom at about 860.
3. **Skin through the chest.** 19 (about x 950-1040, y 368-392) and 20 (about x 875-945, y 370-390): a skin-coloured patch shows on the sweater chest, about 1 eye below the collar. This is new this round. The neck/chin geometry, or the bottom of the head mesh, pokes through the sweater front when the neck flexes forward.
4. **Elbow through the sleeve.** 22: a skin-coloured dot on the back of the right sleeve (about x 1168, y 507).

**Change**
- Belly: reduce lumbar extension a further 5°, or add 3-5° of pelvis tuck, so the front bulge is about 15 px. Keep the 10° upper-spine flex.
- Arms:
  - Shoulder forward flex: about 5°.
  - Elbow flex: about 0-5°.
  - Lengthen nothing.
  - Target: the hands hang just in front of the thighs, fingertips about 20 px below the sock top, as in reference 19 and 21. If the hands then touch the thigh, push them forward with the shoulder, not the elbow.
- Chest poke-through:
  - Cut the head/neck mesh so it ends above the collar line, or weight its lower ring to the chest bone like the collar.
  - Check in 19 and 20 that no skin shows below the collar.
- Sleeve: give the elbow-area sleeve vertices the same weights as the forearm and upper-arm skin under them, or offset the sleeve about 1/20 eye outward at the elbow. Check 22.

## 3. Top 5 changes in priority order

1. **Rest-pose fixes.**
   - Shoulder flex about 5°, elbow 0-5°, so the fingertips hang about 20 px below the sock top in front of the thighs.
   - About 5° less lumbar extension, so the belly bulge is about 15 px.
2. **Skinning.**
   - Stop the neck/head mesh poking through the sweater chest (19, 20).
   - Stop the elbow poking through the right sleeve (22).
3. **Cheeks.** Fill the U-groove so the cheeks run into the lower face. Keep only a 1/20 eye valley from the nose wing to halfway down to the mouth corner, with no profile ridges.
4. **Mouth.** A single arched incised line, centre about 1/10 eye above the corners, with a soft lower swell. No raised upper edge, no striations.
5. **Hair.** A hair-coloured scalp mat about 1/10 eye thick under the strands, so no scalp shows in 14 or 22.

No percentages or scores are given, as the brief requires.
