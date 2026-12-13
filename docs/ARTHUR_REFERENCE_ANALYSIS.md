# Arthur — reference analysis

The approved design is the character sheet in `docs/reference/page01_img0.png`
(also `Element_26_Creative_Treatment.pdf`, pages 1 and 3). It is a generated concept
image, not a 3D asset: everything hidden in it (back of head, soles, inner arms) is
reconstructed to stay consistent with what is visible.

## Method

1. Crop each turnaround figure from the sheet (`tools/review/compare.py` uses the crops).
2. Normalize every measurement to the figure's height **H** = boot sole to hair tips.
3. Measure landmark heights and widths in the front and side views (pixels / H).
4. Render the Blender model with a camera that matches the reference framing
   (85 mm, camera at chest height, figure filling the frame height).
5. Compare side by side and as a 50/50 overlay; correct, re-render, repeat.

No similarity score is used to approve anything: the overlays are for people to read.

## Measurements (front view, fraction of H; 0 = boot sole)

| Landmark | Reference | Rejected v1 | v2 target |
|---|---|---|---|
| Hair tips (top) | 1.00 | 1.00 | 1.00 |
| Scalp crown | ~0.94 | 0.93 | 0.94 |
| Eye line | ~0.87 | 0.84 | 0.86 |
| Mouth | ~0.78 | 0.71 | 0.77 |
| Chin (sinks into collar, no neck) | ~0.745 | 0.68 (long neck) | 0.745 |
| Shoulder line | ~0.75 | 0.66 | 0.75 |
| Sweater/shorts join | ~0.56 | 0.40 | 0.53–0.57 |
| Rolled cuffs (at elbow) | 0.45–0.53 | 0.45 | 0.45–0.53 |
| Shorts hem | ~0.26 | 0.21 | 0.26 |
| Fingertips | ~0.155 | 0.33 → 0.14 | 0.16 |
| Boot top | ~0.16 | 0.11 | 0.16 |

| Width (front, fraction of H) | Reference | Rejected v1 | v2 target |
|---|---|---|---|
| Head (no ears) | 0.21 | 0.25 | 0.22 |
| Ear to ear | 0.38 | 0.33 | 0.40 |
| Shoulders incl. sleeves | 0.55–0.58 | 0.40 | 0.56 |
| Shorts at hips | 0.35 | 0.37 | 0.43 |
| Hand length (wrist→tip) | 0.29 | 0.19 | 0.27 |
| Hand width | 0.20 | 0.11 | 0.19 |
| Boot length (side) | 0.28 | 0.19 | 0.28 |

Side view: the face sits forward of the chest; the upper back is rounded (mild hunch);
the arms hang straight down with the hands in front of the thighs, backs of the hands
facing outward; boot toes reach as far forward as the nose.

## Feature notes

* **Head** — broad, irregular bean shape, widest at the jowls, slightly narrower forehead,
  sunk straight into a thick rolled turtleneck. Lumpy, pressed-together, asymmetric.
* **Eyes** — large bulging off-white beads, close-set either side of the nose bridge.
  Heavy upper lids cover the top ~40% with a second fold above; two bag creases below.
  Small dark pupils sit high, just under the lid (tired, looking up/aside).
* **Brows** — dark brown clay rolls, inner ends higher (worried).
* **Nose** — round terracotta bulb directly below and between the eyes, slightly crooked.
* **Mouth** — long upper lip, wide thin downturned line, small pout below, broad chin.
* **Ears** — very large, thick, round cups facing forward-out, set low (cheek/mouth
  height) and back; C-shaped inner ridge.
* **Hair** — thin, hand-rolled dreadlock strands splaying sideways and back from the
  crown, a few falling forward; scalp shows between roots.
* **Sweater** — mustard, coarse lumpy knit with dark grime blotches; thick turtleneck
  roll; short sleeves rolled into fat cuffs at the elbow.
* **Suspenders** — wide dark worn leather, metal adjuster buckles at chest height,
  leather tabs buttoned to the waistband.
* **Shorts** — dark brown wool, high waist, baggy to the knee, fly seam, pale scratches.
* **Socks / boots** — off-white rolled socks; big, rounded, scuffed dark-brown laced
  boots with thick soles and a loose lace bow.
* **Clay** — matte, grainy, dense dark specks and pits, fingerprints, smudges,
  warm tan base with redder nose/ears.
* **Personality** — quiet, tired, restrained; the neutral face is a subtle frown.

## Status of each item

Kept up to date in `docs/CHARACTER_STATUS.md`.
