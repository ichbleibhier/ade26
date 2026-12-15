# Set references: categorized collection for the V3 bedside benchmark

Third-party film stills and photographs are **not** stored in git. The links point to the
sources that were studied. The approved concept in `docs/reference/` stays the authority, and the
owner's three miniature photos are in `docs/reference/miniature_refs/` (git-ignored).

Each entry records what was observed and how V3 uses it. A source counts as studied only if
it was viewed; nothing here comes from memory alone.

## Sources studied

| Source | What it is |
|---|---|
| [ACMI: Memoir of a Snail props, sets, characters](https://www.acmi.net.au/stories-and-ideas/memoir-snail-props-sets-characters-adam-elliot/) | Museum write-up of the exhibition of the film's handmade props |
| [AWN: Crafting bittersweet stop-motion (Trevor Hogg, Jan 2025)](https://www.awn.com/animationworld/crafting-bittersweet-stop-motion-adam-elliots-memoir-snail) | Production interview with behind-the-scenes set photos |
| [RogerEbert.com: Adam Elliot interview](https://www.rogerebert.com/interviews/living-forward-adam-elliot-on-memoir-of-a-snail) | Director on the handmade approach |
| [Austin Chronicle: How Memoir of a Snail came out of its shell](https://www.austinchronicle.com/daily/screens/2024-11-04/how-memoir-of-a-snail-came-out-of-its-shell) | Production background |
| [AWN: Mary and Max, Elliot and clayography](https://www.awn.com/animationworld/mary-and-max-elliot-and-clayography) | Earlier film, palette and set construction |
| [NFSA: Mary and Max collection](https://www.nfsa.gov.au/collection/curated/mary-and-max-two-maxs-life-goals-come-true) | Archive entry for the earlier film |
| Owner's miniature photos (`docs/reference/miniature_refs/`) | Real handmade miniature interiors, the photographic target |
| Approved concept (`docs/reference/page04_img0.png` and others) | Arthur's world: arched iron bed, tall window, drab palette |

## Production facts that set the rules

* Every object on screen was made by hand: no CGI set extension, thousands of props. **V3 rule:**
  every asset is modelled as a physical object, with a material, a construction method and a
  maker's flaw; nothing is a primitive with a texture.
* Blemishes are left in on purpose. Fingerprints, glue, uneven paint and seams are part of the look.
  **V3 rule:** imperfection comes from construction (a glued seam, a hand-cut leaf edge, an
  uneven pleat), not from a uniform dirt layer.
* Soft furnishings were made from paint and paper; crumpled paper gives a fabric look. **V3 rule:**
  the curtain and wall paper read as paper-craft; the throw is real knit (the hero textile).
* A restricted, desaturated palette with one spot colour marking what matters. **V3 rule:**
  charcoal / tobacco / olive / cream / mustard / rain-grey; the only saturated accent is the red
  DIARY book (Arthur's secret) and the matchbox under the table leg.
* The cinematographer shot with a long snorkel lens on a motion-control rig, low among the props.
  **V3 rule:** camera at Arthur's eye level or lower, long-ish lens, foreground props out of focus.

## Architecture

* Tall narrow windows, walls that lean, ceilings that press down (Elliot's interiors and the
  concept's window). V3: a disproportionately tall sash window, a ceiling lowered at the frame
  top, and a wall bowed a few millimetres.
* Wallpaper over plaster: the paper is a separate printed sheet, so seams, overlaps, lifted edges
  and torn patches show the plaster beneath. V3 keeps the layered wall from V2 and adds damp lines
  under the window.

## Furniture

* Furniture in the films is slightly wrong: too tall, too thin, crooked, repaired. V3: the bedside
  table leans with a matchbox under one leg; a shelf sags under books; the iron headboard is
  hand-bent with braze blobs at the joints.
* Wood is balsa or basswood: thin boards, visible end grain, chipped paint, nail heads, glue at the
  joints.

## Props

* Props tell the story by accumulation: piles, jars, labelled boxes, notes pinned up. V3: Arthur's
  strongman books, a labelled jar of iron fragments, training notes, a worn calendar, one mug, the
  alarm clock, a dumbbell, a struggling plant, photographs.

## Surfaces

* Paper with thickness and curl, fabric with weave scale matching the puppet scale, metal that is
  painted then rubbed through, glass that is thick and wavy (hand-cast resin in practice).

## Lighting and cinematography

* Night interiors in these films are lit by one motivated warm practical against cold ambient
  window light, with deep but readable shadows and no studio rim. V3 lighting studies test this
  against variants (see `docs/SET_BENCHMARK.md`).
* Miniature depth of field: shallow, but the hero prop is sharp; macro inserts are sharp
  throughout.

## Limitations

* Film frames were studied on the web pages above and not saved, so the comparison sheets use only
  the owner's miniature photos and the concept. If the owner wants film stills in the
  comparisons, the stills can be dropped into `docs/reference/miniature_refs/` (git-ignored) and
  added to the `refs` list in `tools/review/bench_compare.py`.
