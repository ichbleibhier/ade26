# Arthur review, round 9 (2026-12-14)

Independent visual review. I judged the images only: review_r9 sheets 01-22, defects_closeups.png, defects.md and landmarks.json, against the reference images (page01_img0, the turnaround crop, and the ref_front/threeq/side/closeup crops shown in the sheets). The renders are untextured clay, so I judged geometry only.

Units:
- eye = render eyeball diameter, about 45 px in sheet 11.
- "px" means pixels of the sheet named.
- Landmark residuals are render minus reference, in reference-crop px, with about ±2 px reference error.

## Automatic checks

- defects.md: head crumbs 0, hair crumbs 0 (10 last round), eye gaps 0/0, spikes 0/0. Clean.
- Landmarks: every fitted point is within 2.7 px.
  - eye_R (0.9, 0.5), eye_L (-0.8, 0.0)
  - nose_tip (1.3, -2.4)
  - mouth corners (-0.8, 1.6) and (-2.2, 1.7), mouth centre (-0.8, -0.6)
  - chin (2.5, -0.8)
  - Not fitted: ear_R is offset about +17-20 x and brow_R_outer about +9 x. This comes from the turned reference and is not a defect, per the owner override.
  - The mouth arch from landmarks is already at or slightly beyond the reference: corners about 2 px lower relative to the centre than the reference's. Do not add more arch.

## Verdict table

| Area | Verdict | Reason / exact change |
|---|---|---|
| **HEAD** | | |
| Skull | APPROVE | The dome height and width read right in 04, 07 and 03 bald. No change. |
| Forehead | APPROVE | The geometry is right; the forehead colour problem is the hair mat (see hair front). |
| Face length & lower face | APPROVE | Eye-to-chin is within landmark error and the lower-face mass matches the owner's forward chin. |
| Cheeks | **REJECT** | The front view is better: the groove at mid-height between nose and mouth has mostly filled. The muzzle bracket is still there in the other views. See R1. |
| Jaw & chin | APPROVE | Forward and downward projection as directed (07 side, 03). Chin residual 2.5 px. |
| Side profile | APPROVE | The brow overhang → nose bulb → lips → forward chin sequence matches 03 apart from the cheek ridges (filed under cheeks). |
| Eye size & placement | APPROVE | Residuals under 1 px; size matches in 09. |
| Pupils & gaze | APPROVE | Pupils sit high and set into the eye, looking up as in the reference (09, 01). The posed sheets 19/20 now match the head sheets. |
| Upper lids | APPROVE | The heavy half-closed lid covers the top ~40 % of the eye as in the reference close-up (09). |
| Lower lids & bags | APPROVE | One soft roll per eye, no ladder (09, defects eye panels). |
| Brows | APPROVE | Thick sausage brows with the inner ends close and the outer ends dropping. The inner points are within 2.3 px. |
| Nose (front) | APPROVE | Bulb size and width are right (01, 09). Tip residual 2.4 px. |
| Nose (profile) | APPROVE | Projection and droop read right in 03 and 07 side. |
| Mouth | **REJECT** | The arch and the faded ends are right. The line is still not a single clean incision. See R2. |
| Ears (shape) | APPROVE | Slightly wider than tall, per the owner override, with a deep bowl and rolled rim (defects ear panels). |
| Ears (placement) | APPROVE | Height and size match: the left-ear points are within 2 px. The right-ear x offset comes from the turned reference and is ignored per the override. |
| Hair silhouette (front) | **REJECT** | New this round: the hair-coloured surface covers the forehead. See R3. |
| Hair silhouette (side/back) | **REJECT** | The scalp no longer shows through (14, 22, defects back panels: good). The new mat has visible edges. See R4. |
| Hair strand character | APPROVE | Twisted, forked, clay-rolled strands with blunt tips, sprayed up and back (08, 14). No crumbs. |
| Neck / attachment | APPROVE | The head sits on the collar without gaps in 11-13. The posed lower neck now follows the chest (19/20). |
| Construction quality | **REJECT** | Zero crumbs and spikes, but three surface faults remain. See R5. |
| Overall identity / expression | **REJECT** | The tired, put-upon Arthur reads clearly from the front. In three-quarter and profile the cheek bracket still gives a simian muzzle (03, 07 side), and the front forehead cap changes his read. This clears when R1-R4 are done. |
| **BODY** | | |
| Overall proportions | APPROVE | Unchanged since round 8. Head : torso : shorts : legs : boots match 11 and 15 within a few px; the 15 deltas are mostly the crown normalisation and pose. |
| Shoulders & neck line | APPROVE | Unchanged since round 8; broad, sloping, hunched (11, 13). |
| Torso / sweater silhouette | APPROVE | Unchanged since round 8. |
| Sweater collar | APPROVE | Unchanged since round 8; a soft roll neck (11, 18). |
| Sleeves & cuffs | APPROVE | Unchanged since round 8; thick rolled cuffs at the reference height. |
| Suspenders & buckles | APPROVE | Unchanged since round 8; the front adjusters and the back straps read right (18). |
| Shorts | APPROVE | Unchanged since round 8; length and flare match. |
| Arms | APPROVE | Unchanged since round 8. |
| Hands | APPROVE | In posed 19 the hand runs about 270 px from cuff to fingertip, against about 275 px in the reference. Width is about 200 px against 200-220. Thumb and finger mass match 16. Size is correct; do not scale. |
| Legs & knees | APPROVE | Unchanged since round 8. |
| Socks | APPROVE | Unchanged since round 8. |
| Boots | APPROVE | Unchanged since round 8; bulbous toe, welt and laces (17). |
| Back view | APPROVE | 14 and 22: strap layout, shorts seat and hair mass all read right. The scalp is now hidden. |
| Stance / posture (19-22) | APPROVE | See the stance notes below. |

## Stance notes

The previous faults are fixed:
- Fingertips in 19 are about 18 px below the sock top, against the reference's ~20 px. They are now level with the reference in 20 as well.
- No skin shows through the sweater chest (19, 20) or the right sleeve (22).
- The posed pupils are correct.

Belly forward of the chest line in 21: about 25 px, against about 15 px in the reference (30 px last round). This is within what I accept for a rest pose. If it reads proud in shots, take another ~3° off the lumbar arch; it is not a gate. Keep the feet turn-out as it is. I found no new skinning faults.

## Exact changes for every REJECT

**R1 Cheeks**
- Find the fault:
  - In 07 three-quarter, a fold runs from the outer corner of the eye bag down to the jaw corner (around x≈1300, y 400→650). It is about 1/8 eye deep with a hard shadow line.
  - In 07 side and 03 no-hair, two vertical ridges stand between the nose and the ear (around x≈1940 and x≈2010, y 450-650).
  - In 10 front, a dark notch sits at each jaw corner just below and outside the mouth corners (around x≈945,y≈345 and x≈1385,y≈350).
- The change:
  - Raise the trough of the fold by about 1/6 eye, so the cheek runs as one convex surface from under the bag to the jaw corner.
  - Spread the cheek-to-lower-face transition over at least 1 eye of width.
  - Flatten the profile ridges to ≤1/30 eye relief.
  - Fill the jaw-corner notches flush.
- The only allowed crease is a soft nasolabial from the nose wing. It must end about 1/2 eye above and outside the mouth corner, at most 1/20 eye deep.
- Target: the reference side and three-quarter views, where the cheek is a smooth pad with no line.

**R2 Mouth**
- Find the fault:
  - In 10 front and three-quarter and in the defects mouth panels, the upper wall of the line carries a row of small beads/striations along its whole length (around x 960-1330, y≈290 in 10 front).
  - A second, lighter parallel edge sits about 1/10 eye below the incision, so the mouth still reads as a slot with two edges.
- The change:
  - Make both walls perfectly smooth, with no beading at any resolution.
  - Collapse it to one dark line at most ~1/12 eye wide, with a single soft highlight on the lower lip side at most.
  - Remove the second edge.
- Keep the current arch (centre about 1/10 eye above the corners) and the faded ends. Landmarks show the arch is already at the reference value.
- **Lower-lip swell (your question):** not required for approval. If you want one, make it a broad rise of at most 1/20 eye directly under the line, blended out over about 0.6 eye of height, with no lower boundary line. Check that it stays invisible as a step in 07 side. If it shows as a pad or pout in profile, leave it out; the reference close-up reads mostly through the down-turned line, not a lip.

**R3 Hair silhouette (front)**
- Find the fault: in 01, 08 front and 02, the hair-coloured surface comes down to about 1/4 eye above the brow tops across the whole forehead. 06 shows this as a magenta arc over the brows, which is render-only.
- In the reference front and three-quarter, the forehead is a skin dome about 1 eye tall above the brows, with strands crossing it from behind.
- The change:
  - Move the front edge of all hair-coloured surface (mat and any front zone) back so it starts at least 1 eye above the brow tops in the centre.
  - Let it reach down to about 1/2 eye above the brows only at the temples.
  - Feather the edge over about 1/4 eye; do not leave a cut line.
  - Leave the strands as they are.

**R4 Hair silhouette (side/back)**
- Find the fault:
  - In 08 side and 03, a lighter diagonal band about 1/3 eye wide runs from the crown down to behind the ear, between the front zone and the mat. It reads as a headband.
  - In the defects back and back-q panels, the mat's lower edge is a hard dark crescent above the nape and ears.
- The change:
  - Close the band, so the mat meets the front zone, or ends with the feathered skin edge from R3, with no strip of a third tone.
  - Pull the mat's lower and side edges up to about 1/4 eye inside the lowest row of strand roots, so the strands always cover the edge.
  - Feather the mat thickness to zero over its last 1/4 eye.

**R5 Construction quality**
1. The mouth beading (R2).
2. The hard mat edges (R4).
3. A small fold or kink on the lower outer rim of the left ear (defects "earL front", around x≈1590,y≈560): smooth the rim so it stays continuous.

## Top 5 changes, in priority order

1. **Mouth:** one smooth incision. Remove the beading and the second edge, and keep the arch and faded ends (R2).
2. **Cheeks:**
   - Fill the three-quarter fold from the bag to the jaw corner by about 1/6 eye.
   - Flatten the two profile ridges.
   - Fill the jaw-corner notches (R1).
3. **Forehead:** pull all hair-coloured surface back to at least 1 eye above the brow tops in the centre, with a feathered edge (R3).
4. **Hair mat:** remove the lighter headband strip, and tuck and feather the mat edges about 1/4 eye inside the strand roots (R4).
5. **Re-render and recheck:**
   - Re-render 07/08/10 and posed 19-22 after these head changes.
   - Smooth the left-ear rim kink (R5).
   - Optional: about 3° less lumbar arch if the belly reads proud.

Body: every row is APPROVED this round, including stance/posture.
