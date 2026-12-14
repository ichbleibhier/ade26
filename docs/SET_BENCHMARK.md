# Bedside craftsmanship benchmark — status

> **V3 in progress (2026-12-13):** the owner's V3 directive, everything tried so far, what worked
> and failed, and the step-by-step plan for the next lead are in `docs/SET_V3_HANDOFF.md`.

Owner's instruction (2026-12-13 critical review, `docs/SET_REVIEW_2026-12-13.md`): before any
more full-room work, rebuild one hero corner (bedside table, alarm clock, lamp, mug, books,
wallpaper, floorboards) to final-production quality, and review it on real renders with
independent reviewers. **Status: not approved, not yet convincing.** Two build and review
rounds are done. Full-room work stays paused until the owner approves this corner.

## How it is built

* Scene: `tools/blender/build_bench.py` is self-contained and does not touch the room build.
  It is deterministic and seeded.
* Run it through the render watchdog:
  `python tools/blender/safe_render.py --script build_bench.py --timeout-min 45 -- --render all --samples 256 --out set/benchmark/vN`.
  Add `--light neutral` for the neutral pass.
* Custom textures: `tools/set/make_bench_textures.py` writes `assets/textures/bench/`. That holds
  the wallpaper print, the handwritten workout note and the book labels.
* CC0 scans (Poly Haven, fetched by `tools/set/fetch_assets.py`) are only layered for surface
  breakup: wood grain, linen, knit, plaster, aged paper. The CC0 `alarm_clock_01` model is used
  as the clock, re-tinted.
* Comparison sheet: `python tools/review/bench_compare.py renders/set/benchmark/vN OUT.png`.
  It pairs the renders with the owner's physical-miniature refs and the concept. The refs are
  internal only and git-ignored.

### Construction

* **Floor:** individual strips with their own width, length, cup, twist and height, plus nail
  heads and a dark underfloor showing through the gaps.
* **Wall:** uneven leaning plaster shell, painted skirting, and separate 0.2-wide wallpaper
  strips. Each strip has its own print offset, tilt, overlap, glue bubbles and paper back.
  One strip has a lifting corner. One has a torn bottom edge showing plaster and paste stains.
* **Table:** three top boards that cup independently, legs that lean and differ in length,
  aprons, a drawer with a gap and a brass knob, a shelf and nails. Charcoal milk paint is worn
  through to tobacco wood on edges and chips, with a mug ring and dust.
* **Mug:** lathe-thrown with throwing rings, a wobbly chipped rim and a lean. The handle is
  voxel-fused into the body. Satin glaze has drips, crazing and iron specks; the raw clay foot
  carries fingerprints.
* **Lamp:** ceramic base, 24-pleat fabric shade with translucency and trim, a bulb, and a cord
  ending in a plug.
* **Jar:** thick irregular glass with volume tint and handling smudges, filled with 15 cast-iron
  fragments. Four more fragments sit on the table. Fragments are convex-hull shapes with rust
  and mill scale.
* **Books:** cloth boards, rounded spines, concave page blocks, edge wear. A five-book pile
  sits on the floor.
* **Paper:** a handwritten workout note with a pencil, plus a pinned strongman poster and a
  calendar with tacks and curl.
* **Bed:** arched iron headboard with spindles and braze blobs, a sagging mattress, a
  cloth-simulated blanket and a pillow.
* **Dumbbell:** a home-cast dumbbell on the floor.

## Review rounds (reports in `docs/reviews/`)

| Round | Renders | Art direction / likeness | Technical |
|---|---|---|---|
| v1 | `renders/set/benchmark/v1/` | far off | not yet (mug, jar, bed far off) |
| v2 | `renders/set/benchmark/v2/` | not yet → far off; lighting and density are the main gaps | better than v1; pebbles, clock and note now work; table, floor and jar macros fail |

## Remaining discrepancies (honest list after v2)

1. **Lighting** does not yet read as the concept's night room. The cold window key and the
   lamp's warm pool are too weak, and the fill is too even. The cinematic grade still sinks the
   left side and under the table.
2. **Density.** The references are packed edge to edge with layered clutter. The corner holds
   about 15 props, and the right half of the frame is empty wallpaper. There is no window or
   shelf behind it.
3. **Palette.** It is still mostly muted grey-olive: clock pale, books pastel. The references
   are warmer and more saturated.
4. **Fabric.** The bedding has no visible weave, fray, tuck or second pillow. The blanket reads
   as a flat sheet.
5. **CG tells remain:**
   * soft "pillowed" edges on wood
   * identical lamp pleats
   * a perfect glass cylinder without bubbles
   * a slightly segmented mug handle join
   * an uncurled note edge
   * identical book slabs without printed titles
   * a regular zigzag on the tear in the wide shot
   * chrome-like highlights on the iron
   * no dust or grime pass
6. **Bugs:**
   * the clock dial renders black in the cinematic light (the glass/shadow interaction)
   * a sloping bed side rail
   * the poster is cropped by the frame
   * the floor macro is near black
   * the table and jar macros focus off-subject
7. **Not built yet:** the remaining deliverables from the review (revised wide shots,
   floor-plan and composition sheet), which wait until the benchmark convinces.

## Next round (v3) plan, from both reviews

* Relight with a small hard cold key from the window side raking the wall, a lamp that throws
  a warm pool on table, wall and pillow, less fill, and a gentler grade.
* Fix the clock dial, the bed rail, the poster crop and macro focus and exposure.
* Bedding: knitted throw with visible stitches, rumpled sheet, second pillow.
* Density: shelf or window edge behind, more of Arthur's things, a dust and grime pass.
* Remove the CG tells listed above.
