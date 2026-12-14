# Character review, round 3: head, hair and body (independent, images only)

Inputs looked at fresh this round: `docs/reference/page01_img0.png`,
`docs/reference/arthur_turnaround_crop.png`,
`renders/arthur/refcrops/ref_front|ref_threeq|ref_side|ref_back|ref_closeup.png`, and every
file in `renders/arthur/review_r3/` (01-18, landmarks.json, defects_closeups.png, defects.md).

Units:
* "eye" = one eyeball diameter in the front head view.
* "ED" = reference eye distance (24 px in the 200 px front crop).
* "hand" = hand length, from wrist crease to the middle fingertip, in the full-figure views.
* "shorts height" = top of the waistband to the hem, front view.

Owner overrides kept: the chin projects forward, and the ears are slightly wider than tall.
I give no left/right ear offsets, because the reference front is slightly turned. Material
work (boot colour value, knit and clay texture) is excluded except where geometry blocks it.
Posture is given as rig rest-pose targets.

The head improved again. Eyes, pupils, brows and the nose cleft are fixed, and the landmark
residuals for eyes and brows are now within about 3 px. The body is rebuilt and now reads
as Arthur's costume (straps, baggy shorts, big hands, proper boots).

## 1. Verdict table

### Head and hair

| Component | Verdict |
|---|---|
| skull/cranium shape | APPROVE |
| forehead | APPROVE |
| face length & lower face | REJECT |
| cheeks | REJECT |
| jaw & chin | REJECT |
| side profile | REJECT |
| eye size & placement | APPROVE |
| pupils & gaze | APPROVE |
| upper lids | REJECT |
| lower lids & bags | REJECT |
| brows | APPROVE |
| nose (front) | APPROVE |
| nose (profile) | APPROVE |
| mouth | REJECT |
| ears (shape) | APPROVE |
| ears (placement) | REJECT |
| hair silhouette (front) | REJECT |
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
| suspenders & buckles | REJECT |
| shorts (shape, waist height, length) | REJECT |
| arms (length, curve, resting pose) | REJECT |
| hands | REJECT |
| legs & knees | REJECT |
| socks | REJECT |
| boots (shape, size, colour value) | REJECT |
| back view | REJECT |
| stance/posture | REJECT |

### Approved rows, one line each
* **Skull/cranium shape:** a tall, smooth, round dome with no temple lumps (07 front/threeq).
  In 04 the cranium outline now overlaps the reference within the noise.
* **Forehead:** smooth, high and unbroken (07).
* **Eye size & placement:** eye residuals are at most 1.75 px (inside the ±2 px reference
  error). Size and spacing match 01.
* **Pupils & gaze:** visible in front and 3/4, looking up and to one side, with the top edge
  touching the lid (01, 02, 09), as in the reference. The pinholes are listed under
  construction.
* **Brows:** dark sausages placed high, inner ends raised (08 front). Residuals 0.4-3.7 px.
  The knobbly surface is material work.
* **Nose (front):** one smooth round bulb, about one eye wide, with the cleft gone (07, 09).
* **Nose (profile):** a big round bulb projecting forward with a clean underside (03, 07 side).
* **Ears (shape):** thick discs, slightly wider than tall, with a rolled rim and a deep bowl
  (07, 08), as the owner specified.

## 2. Rejects: what is wrong and exactly what to change

### Head

**Face length & lower face.** The mouth centre is still 5.2 px (about 1/5 ED) too high, and
the chin is 5.2 px too low (landmarks.json). The philtrum is still short (01, 07 front).
*Change:* lower the mouth line by about 5 px of crop (about 1/5 eye), with the corners moving
less (about 1 px), so the frown arch deepens slightly. Keep the front-view chin bottom where
it is: the extra length the owner wants comes from forward projection, not height.

**Cheeks.** Soft nasolabial folds still run from the nose wings to below the mouth corners.
Jowl pads hang beside the mouth corners (02 3/4 and 07 threeq show a clear jowl bulge at the
mouth corner). The reference cheek is one flat, smooth plane from the bag to the jaw.
*Change:* reduce the folds to about half their current depth. Flatten the jowl pads so the
cheek outline in 3/4 runs straight from the cheekbone to the jaw corner, with no bulge at
mouth level.

**Jaw & chin.** In 03 and 07 side the chin is a soft round knob that still sits about 1/4 eye
behind the lower lip. Below it, the underside drops into a large bulbous sack (also in
defects earR left and earL side). The owner wants a forward-projecting chin. *Change:* move
the chin front forward by about 1/3 eye, so it is level with or just ahead of the lower lip
in profile. Make the jaw underside a firm, near-horizontal line from the chin back to a soft
jaw corner below the ear. Remove the sack (see Neck).

**Side profile.** Three problems: the lid still ends in a thin pointed beak (03, defects eyeR
left / eyeL side), the chin recedes, and the throat sack bulges. *Change:* round the lid front
into a thick roll (see Upper lids). Apply the chin and neck changes. Target profile, top to
bottom: forehead slope → rounded lid dome → big bulb → philtrum → slightly pouted lips → chin
forward at lip level → firm jaw line → straight neck.

**Upper lids.** The lid is a thin shell. Defects "eyeR left" shows a flat, cardboard-like flap
with a stepped notch at its outer end. In profile it tapers to a sharp point. The reference
lid is a fat rolled pillow about 1/3 eye thick (ref_closeup, 09 left). *Change:* thicken the
lid to about 1/4-1/3 eye with a fully rounded front edge. Close the notch at the outer corner
and blend it into the cheek. Keep the current coverage (lid edge touching the pupil top).

**Lower lids & bags.** Still faint: one thin lower-lid line and a shallow fold (09 front/3/4).
The reference has a thick lower-lid roll and one or two puffy bag rolls (09 left). *Change:*
add one rounded bag roll about 1/4 eye tall directly under each lower lid, plus a weaker
second roll below it. These are raised soft forms, not carved lines.

**Mouth.** Besides sitting too high (see above):
* The lower lip is a thick swollen sausage, about 1/3 eye tall (10 front/3/4, defects mouth
  panels), giving a sulky duck pout.
* The philtrum is a raised vertical ridge, like a tab under the nose (10, defects mouth front).

The reference mouth is one fine line with a modest lower lip, about 1/6 eye tall, and a fine
incised philtrum line. *Change:* reduce the lower-lip roll to about half its current height
and projection. Replace the philtrum ridge with a shallow incised vertical line.

**Ears (placement).** The ear tops are correct (0.1-0.3 px). The ear bottoms are 3.8-5.7 px
too low (about 1/5 ED), so the ears extend too far down toward the jaw. *Change:* shorten the
lower half of each ear by about 4-5 px of crop (about 1/5 eye), keeping the top edge where it
is. This also makes the ear slightly wider than tall, as the owner wants. Same on both sides.

**Hair silhouette (front).** In 06 and 15 the side strands droop down and outward to about
ear-top height (magenta at the lower sides). In the reference they fan out more horizontally
and upward, so the burst reads wider and higher (cyan above the render's side strands). The
render is also heavier toward image right. *Change:* raise the outer side strands by about
15-20 degrees so their tips end about 1/2 eye higher. Shorten the lowest drooping strands by
about 1/3. Balance the left and right counts.

**Hair silhouette (side/back).** In 03/08 side there are two separate clusters with bare
scalp between them. The lower one sticks straight back horizontally at ear height, about
1.5 eye past the skull, like a tail. In 14 back the top fan and a small isolated tuft in the
middle of the back of the skull are separated by bald scalp, which reads as a bald patch.
The reference (ref_back, ref_side) has one continuous dense mass from the crown down to about
ear-top height, with the back strands falling outward and downward. *Change:* fill the roots
continuously from the crown down the back of the skull to ear-top height, at about the crown
density, with no bald band. Angle the back strands 30-60 degrees below horizontal, drooping.
Shorten the horizontal "tail" strands to about 3/4 eye beyond the skull. Remove the isolated
tuft or merge it into the mass.

**Hair strand character.** The ropes are good now. No strand visibly floats: the roots lie on
the scalp in defects back/backq. Remaining problems:
* Every strand has the same diameter and is perfectly smooth.
* Several still end in a round ball (08 side, 13).

The reference strands vary in thickness and have a lumpy, knobbly profile. *Change:* vary the
strand diameter by about ±20% between strands. Add a gentle lumpy undulation along each
strand (amplitude about 10% of the diameter). Replace the remaining ball tips with blunt,
slightly irregular ends no wider than the strand. Embed each root about 1/4 strand diameter
into the scalp with a small fillet, so roots read as pushed into clay.

**Neck/attachment.** Below the jaw the neck is a bulbous sack, wider at the bottom than at
the jaw, with a crease where it meets the jaw (07 side, 01 no hair, defects earR left /
earL side). In the body views the collar hides it, but it will show whenever he looks up,
which is his key pose. The reference neck (ref_side) is a straight, thick column from jaw to
collar. *Change:* make the neck a straight cylinder about 80% of the jaw width, the same width
top to bottom. Remove the forward sack, so the throat line runs straight from the jaw
underside to the collar.

**Construction quality.**
* Two tiny dark pinholes on each pupil (09 front/3/4, defects eyeR/eyeL front).
* The lid shell with its stepped notch and pointed beak (defects eyeR left).
* The raised philtrum ridge.
* Sleeve material bleeding onto the hands: a yellow band across the back of each hand and
  forearm (11, 12, 13, 16). The cuff geometry intersects the hand.
* Back suspender ends hook in a J with no tab or button (18 back, 14).
* A small dent or hole on the outer toe of the boot (17 side).
* From behind, the fingertips read as small balls on thin stalks (14).
* An isolated hair tuft on a bald patch (14).

The loose-piece count in defects.md (18) is expected with rooted strands; I saw no visibly
floating strand. *Change:* fix each item above and re-render the same close-ups.

**Overall identity/expression.** He now reads as a sad, sleepy man looking up, which is the
right expression. What still breaks identity: the duck lower lip and short philtrum, the
receding chin with a throat sack, the bald patch and tail of hair at the back, and the
material bleed on the hands. *Change:* covered by the rows above.

### Body

**Overall proportions.** In 15 (same height) cyan runs along both sides from shoulder to
hand: the reference figure is about 12% wider overall, about 6% per side, in shoulders,
upper arms and arm spread. The boots are about 13% narrower than the reference. Head size,
leg length and total height match. *Change:* widen the shoulders and torso by about 1/6 hand
per side. Move the arms out by the same amount. Widen the boots (see Boots).

**Shoulders & neck line.** The render shoulders are round balls with a dip at the collar
(11, 14). The reference shoulder line is a wide trapezoid: one straight slope from the collar
out to a low, round shoulder point (11 left, ref_back). *Change:* fill the dip between collar
and shoulder so the line is straight. Push the shoulder point out about 1/6 hand and down
about 1/8 hand.

**Torso/sweater silhouette.** The sweater ends in a cropped, flat horizontal hem well above
the shorts. From the back it forms a flat shelf (14, 18 back). The reference sweater reaches
the waistband and bunches slightly over it, and the torso is a soft barrel (11 left, 18 left).
*Change:* extend the sweater hem down to the (raised, see Shorts) waistband, with a soft
bunched overhang about 1/8 hand deep all round. Round the back so it is a barrel, not a shelf.

**Sweater collar.** The collar is a smooth high funnel that merges into the chest (11, 18
front). The reference collar is a distinct rolled band with a visible top and bottom edge,
about 1/3 eye tall (11 left, 18 left). *Change:* make the collar a separate rolled tube, about
1/3 eye tall and about 1/4 eye proud of the chest, with a visible crease where it meets the
sweater. Lower the funnel height by about 1/3, so the jaw sits on the roll.

**Sleeves & cuffs.** The cuffs are twisted rope shapes that intersect the backs of the hands
(16), and the sleeve colour bleeds onto the hand (11-13, 16). The reference cuff is a thick
rolled band about 1/2 hand tall, sitting just below the elbow. A short bare wrist shows
below it before the hand widens. *Change:* make the cuff a clean rolled band, about 1/2 hand
tall, wrapping the forearm with no intersection. Raise the cuff's lower edge by about 1/6
hand, so about 1/5 hand of bare wrist shows between cuff and hand. Do not move the hand. Keep
the sleeve colour off the hand geometry.

**Suspenders & buckles.** Front: good. Straps are vertical, the sliders sit at chest height,
and the spacing matches. But the strap ends are pointed metal clips hanging below the
sweater hem (18 front). In the reference each strap ends in a leather tab buttoned to the
waistband. Back: the straps curl into a J at the hem and attach to nothing (18 back). *Change:*
end each strap, front and back, in a short leather tab (about 1/3 hand long) with a button on
the waistband: two front, two back. Remove the hook clips. Back straps run straight down to
their buttons.

**Shorts.** The shape is now right: baggy legs, fly, waistband button, belt loops, seat seam.
Two problems:
* The waist sits about 1/8 shorts height too low. The reference waistband is at about 47% of
  figure height from the top; the render is at about 50% (11).
* The hem has a rolled turn-up; the reference hem is plain and slightly ragged (11 left,
  14 left).

*Change:* raise the waistband by about 1/8 shorts height (about 1/7 hand), keeping the hem
where it is. Replace the turn-up with a plain hem.

**Arms.** The length is right: the fingertips reach sock-top height. But the arms hang close
to the body, and the upper arm is hidden by the sleeve bulk (11, 15). The reference arms bow
outward, elbows out, so the hands hang beside the thighs with space between (11 left, 14
left). *Change:* swing each upper arm out by about 8-10 degrees (pivot at the shoulder) and
bend the elbow slightly outward, so the hand's inner edge sits about 1/6 hand off the shorts.

**Hands: size and placement (as requested).**
* *Length:* reference hand length is about 0.9x shorts height. Render is about 1.0x, but that
  is because the render shorts are short (waist too low). Normalised to figure height, the
  hand length matches the reference (both about 26% of figure height). **Keep the hand
  length.** Raising the waist (see Shorts) brings the ratio to 0.9.
* *Width:* across the knuckles including the thumb, the reference hand is about 1.2x one
  shorts leg. Render is about 1.2x. **Keep the width.**
* *Placement:* yes, there should be a short bare wrist (about 1/5 hand) between the cuff and
  where the hand widens. Get it by raising the cuff (see Sleeves). Do not lower the hand: the
  fingertip height (sock top) is already correct.

*What still needs fixing:* sleeve material on the back of the hand, and the cuff intersection
(16). From behind, the fingers look thin with ball tips (14). The reference fingers stay
thick to the tip and end in a flat, rounded pad. *Change:* thicken the last third of each
finger by about 20% and flatten the tip into a rounded pad, not a ball. The thumbs and front
fingers (16) are good; keep them.

**Legs & knees.** The bare shin between the shorts hem and the sock top is about 25% shorter
than in the reference (11). *Change:* lower the sock top by about 1/8 hand. Do not change the
shorts hem.

**Socks.** The socks are plain tubes, and from behind they look lumpy (14). The reference has
a distinct folded-down roll at the top, about 1/4 of the visible sock height (11 left, 17
left). *Change:* add a rolled band about 1/4 sock height at the top, slightly proud of the
tube. Make the back match the front, with no lumps.

**Boots.** The shape now reads right: round toe, padded collar, laces lying flat. Geometry
problems:
* About 13% too narrow (15).
* The sole is a thin welt, about half the reference sole thickness, with no distinct heel
  block (17 side). The reference has a chunky sole and a separate heel.
* There is a dent on the outer toe (17 side).

The colour value is material work. The geometry does not block it, as long as the surfaces
stay smooth enough to take the scuffing. *Change:* widen the boots about 13%. Double the sole
thickness and give it a separate heel block about 1/3 of the boot length. Fill the dent.

**Back view.** The isolated hair tuft on a bald patch, the J-hook straps with no buttons, the
cropped sweater shelf, the thin ball-tipped fingers and the lumpy socks are all visible
(14). *Change:* covered by the Hair, Suspenders, Torso, Hands and Socks rows.

**Stance/posture (rig rest-pose targets).** The render stands bolt upright with the feet
parallel (11, 13). Targets from the reference (13 left, 12 left):
* Upper back rounded; the chest leans forward about 8 degrees from vertical.
* Shoulders about 1/4 hand forward of the hips in side view.
* Head pushed forward about 1/3 eye and tilted up about 12 degrees.
* Knees bent about 5 degrees.
* Each foot turned out about 12 degrees.
* Feet a little closer, with the boots nearly touching at the heels.

## 3. Five changes that would most improve likeness (priority order)

1. **Lower face and neck.** Lower the mouth about 1/5 eye. Halve the lower-lip pad. Make the
   philtrum an incised line. Bring the chin forward about 1/3 eye (owner directive) with a
   firm jaw line. Replace the throat sack with a straight neck column. Halve the cheek folds
   and flatten the jowls.
2. **Back and side hair mass.** Root the hair continuously from the crown to ear-top height
   with no bald patch, the back strands drooping 30-60 degrees down. Shorten the horizontal
   tail. Raise the side strands about 15-20 degrees. Vary thickness, remove ball tips, embed
   the roots.
3. **Cuffs and hands.** Make clean rolled cuffs that do not intersect the hands, raised about
   1/6 hand so a short bare wrist shows. No sleeve colour on the hands. Keep the hand size;
   thicken the fingertips into pads.
4. **Sweater, collar and waist.** Raise the waistband about 1/8 shorts height. Extend the
   sweater to it with a soft bunched hem and a barrel back. Make the collar a separate rolled
   band. Widen the shoulders into a straight sloped line, about 1/6 hand wider per side, with
   the arms swung out to match. End the suspenders in buttoned leather tabs front and back.
5. **Eyelids, ears and boots.** Make the upper lids fat rolled pillows with no notch or beak,
   and add puffy bag rolls. Shorten the bottom of each ear by about 1/5 eye. Boots about 13%
   wider with a double-thick sole and a separate heel. Then set the rest-pose slouch, head
   tilt and foot splay in the rig.
