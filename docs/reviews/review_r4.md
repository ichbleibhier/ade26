# Character review, round 4: head, hair and body (independent, images only)

Inputs looked at fresh this round: `docs/reference/page01_img0.png`,
`docs/reference/arthur_turnaround_crop.png`,
`renders/arthur/refcrops/ref_front|ref_threeq|ref_side|ref_back|ref_closeup.png`, and every
file in `renders/arthur/review_r4/` (01-18, landmarks.json, defects_closeups.png, defects.md).

Units:
* "eye" = one eyeball diameter in the front head view.
* "ED" = reference eye distance (24 px in the 200 px front crop).
* "hand" = reference hand length, from wrist crease to the middle fingertip.
* "FH" = figure height, crown to sole, in the full-figure views (both figures are about
  980 px tall in 11).

Owner overrides kept: the chin projects forward, and the ears are slightly wider than tall.
No left/right ear offsets. Materials excluded. Posture is given as rig rest-pose targets.

Summary: the head is now close. 12 of 22 head rows pass. The body has two new structural
problems that dominate the silhouette:
1. **The shoulders and upper arms form one horizontal bar** (the lanes' own concern is
   confirmed).
2. **The whole shoulder line sits too low.** This leaves a long bare neck and almost no
   sweater chest.

Fix these first; several other body rows follow from them.

## 1. Verdict table

### Head and hair

| Component | Verdict |
|---|---|
| skull/cranium shape | APPROVE |
| forehead | APPROVE |
| face length & lower face | REJECT |
| cheeks | REJECT |
| jaw & chin | APPROVE |
| side profile | REJECT |
| eye size & placement | APPROVE |
| pupils & gaze | APPROVE |
| upper lids | REJECT |
| lower lids & bags | APPROVE |
| brows | APPROVE |
| nose (front) | APPROVE |
| nose (profile) | APPROVE |
| mouth | REJECT |
| ears (shape) | APPROVE |
| ears (placement) | APPROVE |
| hair silhouette (front) | APPROVE |
| hair silhouette (side/back) | REJECT |
| hair strand character | REJECT |
| neck/attachment | REJECT |
| construction quality (gaps, seams, spikes, jaggies, stubs) | REJECT |
| overall identity/expression | REJECT |

### Body

| Component | Verdict |
|---|---|
| overall proportions (head-to-body, leg length) | REJECT |
| shoulders & neck line | REJECT |
| torso/sweater silhouette | REJECT |
| sweater collar | REJECT |
| sleeves & cuffs | REJECT |
| suspenders & buckles | APPROVE |
| shorts (shape, waist height, length) | APPROVE |
| arms (length, curve, resting pose) | REJECT |
| hands | REJECT |
| legs & knees | APPROVE |
| socks | APPROVE |
| boots (shape, size, colour value) | REJECT |
| back view | REJECT |
| stance/posture | REJECT |

### Approved rows, one line each
* **Skull/cranium shape:** a smooth tall dome that matches the reference outline in 04.
* **Forehead:** smooth and high, no shelf (07).
* **Jaw & chin:** in profile the chin now sits level with the lip line and reads as
  projecting forward (03, 07 side), as the owner asked. The sack is gone. The lip problem is
  a separate row.
* **Eye size & placement:** residuals ≤1.7 px (landmarks.json).
* **Pupils & gaze:** visible, gazing up and to one side, tucked under the lid (01, 09). The
  pinholes are under construction.
* **Lower lids & bags:** a soft lower-lid roll plus a bag roll is now visible (09 front/3/4).
* **Brows:** high, inner ends raised, residuals ≤3.6 px (05).
* **Nose (front) and nose (profile):** one smooth round bulb with a clean underside (07, 09).
* **Ears (shape):** thick discs, slightly wider than tall (07).
* **Ears (placement):** tops at 0 px, bottoms now 1.6-3.2 px (inside about the ±2 px
  tolerance plus the turned reference).
* **Hair silhouette (front):** in 15 the fan is balanced, with width and crown height
  matching the reference. The remaining 06 differences track the reference's slight turn.
* **Suspenders & buckles:** vertical straps, chest sliders, and buttoned tabs front and back
  (11, 14, 18). In side view they must follow the new shoulder shape (see Shoulders).
* **Shorts:** baggy legs, fly, button, belt loops, seat seam and a plain hem. The waistband
  is now at about 45% FH from the top, against the reference's 47% (11, 18).
* **Legs & knees:** thin legs, and the bare shin above the socks now matches (11).
* **Socks:** an off-white tube with a rolled top (17 front). How much sock shows is handled
  under Boots.

## 2. Rejects: what is wrong and exactly what to change

### Head

**Face length & lower face.** **No measurable change since round 3:** the mouth centre is
still -5.18 px (round 3: -5.17) and the chin +4.87 px (round 3: +5.17). In 01 the philtrum
is still about 0.37 ED from nose bottom to mouth; the reference's is about 0.6 ED. Either
the mouth move did not land or it was undone. *Change:* move the whole mouth (line, lips,
corners) down by 5 px of crop (about 1/5 eye). Verify in landmarks.json that mouth_centre
is within ±2 px before the next review.

**Cheeks.** Marionette folds still run from the nose wings past the mouth corners to the jaw
(07 front, 10 front). In 3/4 a deep diagonal fold crosses the whole cheek (02, 07 threeq).
The reference cheek is smooth. *Change:* remove the diagonal 3/4 cheek fold entirely.
Reduce the marionette folds to a faint crease, about 1/3 of their current depth.

**Side profile.** Two problems:
* The lips project as a duck bill. In 03 and 07 side the lower lip juts about 1/2 eye ahead
  of the philtrum, with a deep notch between the lips.
* The upper lid still ends in a pointed wedge (07 side, defects eyeR left).

The reference profile has only a slight pout. *Change:* cut the lip projection to about
1/4 eye ahead of the philtrum and close the notch to a shallow crease. Round off the lid
wedge (see Upper lids).

**Upper lids.** From the front the lids are now fat rolls, which is good. But the outer end
still finishes as a flat flap with a stepped notch (defects eyeR left) and a pointed wedge in
profile (07 side, defects eyeL side). *Change:* carry the roll's round cross-section all the
way to the outer corner, then taper it into the temple over about 1/3 eye. Close the notch.
No point should stick out past the lid roll in profile.

**Mouth.** The lower lip is still a big pad, about 1/3 eye tall, wedge-shaped and
projecting (10 front/3/4, defects mouth panels). The incised philtrum is now correct.
*Change:* reduce the lower lip to about 1/6 eye tall and about half its current
projection, with a soft rounded edge rather than a wedge. Lower the mouth as above.

**Hair silhouette (side/back).** In 14 and defects back/backq the back hair is now a top
fan plus one horizontal row of short drooping stubs, with a bare band of scalp between them
and bare nape below. It reads as planted rows or plugs. The reference back (ref_back) is one
continuous mass. *Change:* add 2-3 more staggered root rows between the crown fan and the
current row, so no scalp band wider than one strand diameter shows. Lengthen the back
strands by about 50% so they overlap the row below.

**Hair strand character.** Many strands now fork into short Y-branches every few
diameters, which reads as dry twigs, especially at the back and side (13, 14, defects
back). The reference strands are mostly single ropes with occasional knobs. *Change:* allow
at most one fork per strand, on no more than about 1/3 of the strands. Keep the varied
thickness and the blunt tips.

**Neck/attachment.** The neck is now straight, but it is about 45-55% of the jaw width and
shows as a long bare column above the collar (01, 11, 12, 18 front). The reference shows
no neck: the jaw sits on the collar roll. *Change:* widen the neck to about 80% of the jaw
width. Raise the collar to meet the jaw (see Shoulders), so at most about 1/6 eye of neck
shows in front view.

**Construction quality.**
* There are still two pinholes on each pupil (09, defects eyeR/eyeL front).
* The lid notch.
* The duck-lip notch.
* The cuffs are bangles floating around a thinner wrist (16, 18).
* From behind, the fingertips read as balls (14).
* The boot sole flares out like a plinth (17).
* The hair root rows.

*Change:* fix each item. The hair loose-piece count (20) is expected; I saw no visibly
floating strands.

**Overall identity/expression.** From the neck up he now reads as Arthur: sad, sleepy,
looking up. Three things break it: the duck lip, the bobble-head neck, and the coat-hanger
shoulders. *Change:* covered above and below.

### Body

**Overall proportions.** In 11 (both about 980 px tall):
* The render shoulder top is at about 380 px against the reference's 320. The shoulder and
  collar line is about 6% FH (about 1/4 hand) too low.
* The sweater chest, collar to hem, is about 130 px against the reference's 180, so about
  30% too short.
* The bare neck fills the gap.
* In 15 the hands and forearms stick out about 1/6 hand further than the reference on each
  side (magenta), while the reference upper chest and shoulders are fuller (cyan).

*Change:* raise the shoulder and collar line by about 6% FH so the jaw sits on the collar.
Lengthen the sweater body to match: the chest should be about 18% FH from collar to
waistband.

**Shoulders & neck line.** The shoulders and upper arms form one straight horizontal bar
from collar to elbow: a coat hanger, or a T-pose shelf (11, 12, 14, 18). The reference
shoulder is a sloped dome, and the upper arm then hangs down. *Change:* make the shoulder
line slope down about 25-30 degrees from the collar to the shoulder point. Round the
shoulder point. The arm must leave it downward (see Arms).

**Torso/sweater silhouette.** The sweater is essentially a horizontal sausage across the
shoulders. The body below it is only a short band before the shorts begin (18 front and
back). The reference sweater is a barrel covering the chest and belly down to the waistband
(18 left). *Change:* after raising the shoulders, give the sweater a full chest and belly,
widest at mid-chest (about the shoulder width), with a soft bunched hem at the waistband.

**Sweater collar.** It is now a separate roll, but it is thin (about 1/5 eye) and sits low
on a long neck (11, 18). *Change:* thicken it to about 1/3 eye and raise it with the
shoulders so the jaw rests on it.

**Sleeves & cuffs.** The sleeves run horizontally (see Shoulders). The cuffs are thin
torus bangles around a narrower wrist, with a visible gap (16 front/3/4, 18 front/back).
The reference cuff is the sleeve's own rolled end: a thick band, flush with the sleeve,
around a thick forearm. *Change:* with the arm hanging (see Arms), end the sleeve at the
elbow, at about waistband height, in a rolled band about 1/2 hand tall. The band should be
continuous with the sleeve and have no gap to the forearm. Thicken the forearm under the
cuff to fill it.

**Arms.** Two problems:
* The upper arm leaves the shoulder horizontally and the forearm drops vertically, so the
  elbow is a sharp 90° corner out at hip-width (11, 12, 14, 18).
* In 15 the hands sit about 1/6 hand too far out on each side.

The reference upper arm hangs about 15-20 degrees out from vertical, the elbow is at about
waistband height, and the forearm angles slightly back in, so the hands hang beside the
thighs (11, 14 left). *Change:* rotate each upper arm down to about 15-20 degrees from
vertical, with the elbow at about waistband height. Angle the forearm about 5-10 degrees
inward. The inner edge of each hand should sit about 1/10 hand off the shorts.

**Hands (size and placement).** The hands grew. In 11 the render hand runs from the wrist at
about 560 px to the fingertips at about 860 px, which is about 31% FH. The reference runs
600-860 px, about 26% FH. The width across the knuckles is about 185 px against the
reference's 165 (11). So the hands are about 15% too long and about 12% too wide. From
behind the fingertips are still balls (14). *Change:*
* Scale each hand to about 0.86x, pivoting at the fingertips, so the fingertips stay at
  sock-top height (correct now).
* Target: hand length about 26% FH (0.9x shorts height); width across the knuckles about
  1.2x one shorts leg.
* After the arm change, about 1/5 hand of bare wrist should show between the cuff and where
  the hand widens.
* Make the fingertips flat rounded pads in the back view as well as the front.

**Boots.** As the lane suspected:
* The sole is a thick slab, about 1/3 of the boot height, flaring out like a plinth (13, 17
  side).
* The upper is squat.
* The toe is long and flat in side view.
* The laces are a small stringy cluster near the collar only (17 front).

The reference sole is about 1/7 of the boot height, with a separate heel. The toe is round
and slightly sprung up. The laces are thick cords crossing the whole instep from collar to
toe cap. *Change:*
* Halve the sole thickness to about 1/7 of the boot height, with straight sides (no flare)
  and a heel block.
* Keep the upper's height. The boot collar then drops by about 1/15 hand, so about twice as
  much sock shows.
* Shorten the toe by about 10% and give it about 1/10 hand of toe spring.
* Make the laces about 1.5x thicker, with 4-5 crossings spanning from collar to toe cap.

**Back view.** The coat-hanger shoulder bar, the bangle cuffs, the hair plug rows, the ball
fingertips and the plinth soles all show (14). *Change:* covered by the rows above.

**Stance/posture (rig rest-pose targets, unchanged from round 3).** The render is still bolt
upright with the feet parallel (11, 13). Targets:
* Chest leaning forward about 8 degrees, with the upper back rounded.
* Shoulders about 1/4 hand forward of the hips in side view.
* Head forward about 1/3 eye and tilted up about 12 degrees.
* Knees bent about 5 degrees.
* Each foot turned out about 12 degrees, heels nearly touching.

## 3. Five changes that would most improve likeness (priority order)

1. **Shoulders, upper arms and sweater body.** Raise the shoulder and collar line about
   6% FH (1/4 hand), so the jaw sits on a thicker collar roll and the neck stalk disappears.
   Slope the shoulders 25-30 degrees. Hang the upper arms 15-20 degrees from vertical, with
   the elbow and cuff at waistband height. Build a full barrel chest and belly down to the
   waistband.
2. **Hands and cuffs.** Scale the hands to about 0.86x, pivoting at the fingertips (target
   26% FH long). Make the cuffs flush rolled sleeve ends with no bangle gap, over a thick
   forearm, leaving about 1/5 hand of bare wrist. Give the fingertips pads from behind.
3. **Lower face.** Actually lower the mouth by 5 px of crop and verify it in landmarks.json
   (no change since round 3). Shrink the lower lip to about 1/6 eye, with half the
   projection and no duck-bill notch. Remove the 3/4 cheek fold and cut the marionette folds
   to 1/3.
4. **Boots.** Halve the sole to 1/7 of the boot height with no flare. Shorten and spring the
   toe. Use thicker laces across the whole instep. About twice as much sock shows.
5. **Back hair and lids.** Fill the back with 2-3 more staggered root rows and longer
   strands, with no bald band. Limit forks to one per strand on a third of the strands. Round
   the lid's outer end with no notch or wedge. Remove the pupil pinholes. Then set the
   rest-pose slouch, head tilt and foot splay in the rig.
