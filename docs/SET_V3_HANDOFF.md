# Set lane handoff: V3 bedside benchmark (for the next lead agent)

Written 2026-12-13 by Claude (Opus 5.5) at the owner's request, to hand the environment lane over
mid-V3. Read `AGENTS.md`, `docs/HANDOFF.md`, `docs/PRODUCTION_PLAN.md` first, then this file, then
`docs/SET_BENCHMARK.md`, `docs/SET_ART_DIRECTION.md`, `docs/SET_REFERENCES.md`, `docs/reviews/`.

## 1. Where things stand (one paragraph)

The owner paused full-room work (`docs/SET_REVIEW_2026-12-13.md`) until one **bedside corner**
reaches final-production craftsmanship. V1 and V2 of that benchmark were built
(`tools/blender/build_bench.py`), rendered and reviewed by independent reviewer agents; both were
judged far below target ("an unfinished realistic video game interior"). The owner then issued
the **V3 Environment Reconstruction directive** (summarized in section 3). V3 is in progress:
skill discovery is done, the hero-asset techniques are built and **proven on a test bench with
real renders**, the reference collection is written. **The V3 scene itself is not built yet**,
there are no V3 lighting studies, no V3 reviews. Nothing in V3 is approved. Full-room work stays
paused until the owner explicitly approves the benchmark.

## 2. Rules that still bind this lane

* Do not touch the character lane: `tools/sculpt/*`, `assets/meshes/arthur/*`,
  `tools/blender/clay_materials.py` (import it, never edit), `build_arthur.py`, `poses.py`,
  `rig_arthur.py`, `validation_extras.py`, `tools/review/{ref_masks,side_by_side,validate,clay_preview,contact_sheet}.py`,
  `tools/sculpt/arthur_dims.py`, `requirements.txt` changes. The working tree on the render PC has
  **uncommitted character-lane edits**; never stage them (`git add` named paths only).
* `tools/blender/safe_render.py` and `tools/render_lock.py` exist on the render PC but are
  uncommitted and belong to the character lead. Use them, don't commit them.
* One Blender render at a time (render lock). Adaptive subdivision stays off (it froze the PC).
* Branch `claude/apartment-set`. Never merge to `main` or push without the owner's say-so.
* No invented similarity percentages; every likeness or quality claim needs a real render.
* Downloads: CC0 only, no `.blend` or executables, no logins. Third-party film stills and the
  owner's miniature photos stay out of git (`docs/reference/miniature_refs/` is git-ignored).
* Cost policy (`docs/HANDOFF.md` §6): Opus for art-direction judgement and reviews, Sonnet for
  well-specified building, Haiku for trivial jobs.

## 3. The V3 directive (condensed; the owner pasted it in chat 2026-12-13)

V3 must be a substantial artistic reconstruction, not a polish pass. Target: a photograph of a
handcrafted miniature from a melancholic adult stop-motion film (Memoir of a Snail, Mary and Max,
the approved concept, real miniature sets).

* **Skill discovery** with `find-skills`; install vetted skills; document found / selected / why /
  used / improvement / limits (section 6 below is that report so far).
* **Methods**: reconsider pure procedural; sculpting, displacement, photo / hand-painted / CC0
  textures, AI-assisted and hybrid are all allowed. Keep it reproducible.
* **Mixed-material set**, not all clay: balsa and timber, cardboard, papier-mâché, plaster,
  printed paper, fabric, plasticine, ceramic, glass, wire, cast metal, aged hardware. For each
  asset decide material, construction, resulting imperfections, handling wear, macro look. No
  universal procedural dirt.
* **Composition**: a rich, intimate bedside corner with a disproportionately tall rain-streaked
  window, a crooked bedside table, the arched iron headboard, thick rumpled bedding plus a
  substantial knitted throw, aged lamp that lights its surroundings, battered alarm clock,
  handwritten notes, individually designed books, the jar of iron pebbles, photographs, peculiar
  handmade objects, layered wallpaper and plaster, background shelving. Foreground / midground /
  background layers, no empty wall, only meaningful props.
* **Hero asset bars**: iron pebbles (dark iron, real metallic reflection, local oxidation, worn
  highlights, casting flaws, not chrome, not rocks); wood (grain at miniature scale, boards, warp,
  chips, joinery, nails, uneven paint); books (titles, uneven page blocks, curved spines, damaged
  corners); paper (thickness, curl); bedding (real knit / weave, fibre, folds, fray); lamp
  (uneven pleats, seams, translucency); glass (wall thickness, irregularity, rims, smudges);
  mug (handle join, rim, glaze); clock (aged metal, screws, glass; **fix the black dial**); walls
  (layered plaster, paper seams, peeling, cracks, curvature).
* **Surrealism**: subtle expressionism (tall window, bowed walls, crooked frames, sagging shelves,
  odd proportions, low ceiling, irregular floor). Melancholy, not horror.
* **Lighting**: motivated night. Cold desaturated blue-grey rain-window light plus a distinct warm
  tungsten lamp pool; real indirect, contact shadows, falloff, slight atmosphere; deep but
  readable shadows. No uniform ambient, orange grade, studio rim, bloom or crushed blacks.
  **Several cheap lighting studies, pick one with reasons.**
* **Palette**: charcoal, tobacco, faded olive, dusty cream, muted mustard, aged plaster, dark iron,
  rain-grey blue. No pastels. Cool shadows, restrained warm highlights.
* **Storytelling**: quiet, persistent, lonely, peculiar, frustrated Arthur: repaired items, photos,
  worn exercise calendar, training notes, struggling houseplant, odd book titles, one mug, clock,
  worn exercise gear, jars of iron fragments, subtle jokes.
* **Camera**: miniature DOF, camera at Arthur's scale, foreground occlusion; material close-ups
  sharp and well exposed.
* **Fix known issues**: black clock dial, sloping bed rail, cropped poster, macro focus and
  exposure, weak lamp, weak window light, no knit structure, uniform pleats, cylindrical glass,
  no book titles, no handling marks or dust.
* **Coordinate with Arthur**: match his scale, hands, contact points; support the shelf-collapse
  storyboard; removable walls and ceiling; use a correctly scaled proxy; never redesign him.
* **Review**: holistic first (does it pass as a miniature photograph, mood, identity, believable
  materials, story, handcrafted look, does it hold up under neutral light). No credit for features
  that exist but are executed poorly. Iterate autonomously; keep versions for comparison.
* **Deliverables A–J**: A cinematic benchmark; B neutral-light benchmark; C comparisons against
  concept, V1, V2, miniature refs; D sharp close-ups (pebbles, jars, wood, wallpaper/plaster,
  bedding, throw, books, mug, clock, lamp, construction); E lighting studies with reasoning;
  F honest assessment, no percentages; G skill discovery report; H methodology report with
  visuals; I editable `.blend` (packed or documented); J version control (preserve V1/V2, stay on
  the branch, no push/merge without authorization).

## 4. History: what was tried, what happened, why

### V1 (procedural clay-miniature corner)
Built in `build_bench.py`: individual floor strips with nails, plaster shell with separate
wallpaper strips (peel and tear), board-built table, lathe mug with voxel-fused handle, glass jar
of convex-hull "pebbles", cloth books, pleated shade, CC0 alarm clock, handwritten note, iron bed
corner with cloth-sim blanket. Reviews (`docs/reviews/bench_v1_*`): art direction "far off",
technical "not yet".

### V2 (fix pass)
Fixed: black glass interiors (shadow-ray transparency trick), missing note/poster images (UV
layer), silver pebbles and nails (edge mask too wide), wall ending in frame, stair-stepped tear.
Reviews (`docs/reviews/bench_v2_*`): art direction "not yet / far off" (lighting and density are
the main gaps); technical: pebbles, clock and note work; table, floor and jar macros fail; mug
handle segmented; glass a perfect cylinder; books identical; bedding flat. Some reviewer claims
were wrong (said the lamp was unlit and there was no blanket); check claims against renders.

Known V2 bugs still open (fix in V3): clock dial renders as a **black disc in the cinematic
camera** (macro is fine, so suspect the shadow-ray / transparent-bounce path at that angle, or the
glTF glass material being replaced on the wrong slot; test by hiding `clock_glass` objects);
**bed side rail slopes** (it is one tube from the post straight along −Y at z 0.19 and sinks
into the sagging mattress, which reads as a slope: support it with a foot-end post and keep it
below the mattress); **poster cropped** by the frame (move it, or reframe); floor macro near black
and generally under-exposed macros (macro exposure is a flat `EXPO` 0.7; light them).

### Errors met while coding (and the fixes, so you don't repeat them)
* `clay_materials.G.mix` is colour-only: passing scalars fails with
  `bpy_struct: item.attr = val`. Use the scalar `lerp(g, f, a, b)` in `bench_v3_assets.py`.
* Metallic is a 0/1 switch; mix two shaders (bare metal vs oxide) instead of in-between values.
* Glass: without the Light Path "Is Shadow Ray" → Transparent mix, anything behind glass is black
  (caustics are off).
* `bmesh.ops.create_grid(calc_uvs=True)` needs `bm.loops.layers.uv.new()` first.
* The bevel-node edge mask covers whole small objects unless the radius is tiny.
* Cloth: step `frame_set` through the frames, then `bpy.data.meshes.new_from_object`.
* Principled **Sheen Tint defaults to white**, which turned the knit pale pink-cream at grazing
  angles. Tint sheen with the yarn colour.
* Displacement needs enough subdivision: at level 3 the stitches blurred into bobbles, level 4
  (≈0.5 mm vertex spacing) shows the V loops.
* Wallpaper peel and tear strips must be chosen by x position, not strip index.
* The jar label's UVs came out mirrored; and shade trim must sit outside the pleat amplitude.
* `build_bench.py` used to call `main()` at import; it now has an `if __name__ == "__main__"`
  guard so V3 modules can import it.

## 5. V3 work done (all reproducible from scripts)

| File | What |
|---|---|
| `tools/set/make_bench_v3_textures.py` | Generates `assets/textures/bench_v3/`: `knit_height.png` (16-bit stockinette: two leaning loops per stitch, 2-ply twist, per-stitch tension, fibre fuzz), `knit_color.png` (striped tobacco / mustard / cream hand-knit, heathered), `rain_height.png` (beads plus running streaks for the window glass normal map), `book_covers.png` (atlas of 8 designed covers and spines: IRON WILL, THE STRONG MAN'S HANDBOOK, COLLECTING SMALL THINGS, ATLAS METHOD, DIARY (the red spot-colour book), SMALL IMPROVEMENTS, ON PERSISTENCE, FERROUS METALS), `jar_label.png` ("IRON No.3, 1986-87"), `matchbox.png` (for under the short table leg). Runs in ~25 s. |
| `tools/blender/bench_v3_assets.py` | Hero builders that import `build_bench` helpers: `make_iron_fragment` + `m_cast_iron` (broken cast-iron chunks: lumpy sand-cast skin, 1–2 fracture planes with granular relief flagged in a `frac` attribute, mill scale, bare metal only on worn highs, rust in pits and crevices); `m_knit`, `knit_uv_scale`, `displace_knit`, `add_fringe` (cloth-settled throw with **geometric** stitch displacement, knotted fringe); `m_book_cover`, `make_book` (boards with bumped corners, curved spine, offset signatures with concave fore-edge, UV-mapped to the atlas); `make_jar`, `m_glass3`, `m_bubble` (hand-blown wavy wall, rolled rim, thick base with punt, seed bubbles, paper label with a lifting corner, ribbed tin lid); `make_shade`, `m_shade3` (26 pleats of uneven width, glued seam flap, tilt, tea stains, heat-browning at the top, translucent); `make_plant` (chipped terracotta, wire stems, cut-paper leaves, some brown); `make_photo`. |
| `tools/blender/test_bench_v3_assets.py` | Test bench: renders each hero asset sharp under neutral light. `blender -b --factory-startup -P tools/blender/test_bench_v3_assets.py -- --views iron,knit,books,jar,shade,plant --res-pct 40 --samples 48` → `renders/set/benchmark/v3_tests/`. |
| `renders/set/benchmark/v3_tests/sheet.png` | The evidence for the table below. |
| `docs/SET_REFERENCES.md` | Categorized reference collection with sources studied and the rule each one sets. |

### Test-bench verdicts (from the real renders, judged by me, not yet independently reviewed)
* **Knitted throw: works.** Clear stockinette V columns with ply twist, real relief and
  shadowing; the biggest jump from V2's flat blanket. Still to check: the stripes show only when
  more of the throw is visible; fringe not yet inspected close; cost is a level-4 subdivision.
* **Iron fragments: much better, not final.** Dark mill-scale iron with rust packed into
  crevices and bright fracture faces; no longer chrome. Remaining: rust collects as a ring where
  fragments touch the ground (the AO mask sees the contact), the fracture faces can look like
  sliced flat cuts (bevel them more, roughen the cut line), and highlights should be a little
  brighter on worn convex highs.
* **Jar: works.** Thick wavy glass, rolled rim, readable handwritten label, bubbles. Needs a
  look with iron fragments inside under the night light.
* **Books: works.** Titles legible on spines and covers, rounded spines, worn edges. Page-block
  separation is subtle at this camera.
* **Lamp shade: works.** Uneven pleats, seam, stains, trims outside the pleats. Needs to be judged
  lit from inside (the bulb).
* **Plant: acceptable.** Droops and browned leaves read as struggling; leaves are flat-coloured
  and the soil is a plain lathe disc, so it needs a texture pass if it is a foreground prop.

## 6. Skill discovery report (deliverable G, so far)

Searched with `npx -y skills find <query>` for: Blender environment, sculpting, fabric / textile
shaders, Cycles lighting, geometry nodes, miniature / stop-motion, colour grading, photogrammetry,
AI 3D generation, render comparison, and others (13 queries). Three candidate repos were cloned
and **read without executing anything** by a Sonnet subagent: `roble3/cc-blender-skill`,
`el4cteo/blender-skills`, `arjun988/blender-skills`. No script in them makes network calls, uses
credentials or changes the system.

* **Installed globally** (`npx skills add … -g -y`): `el4cteo` `blender-time-of-day`,
  `blender-compositing`, `blender-weather-fx`, `blender-texturing`; `roble3` `blender-lighting`.
  Already present: `blender-modeling`, `blender-materials`, `color-grading-finishing`.
* **What they contributed**:
  * `blender-time-of-day` (`references/night-and-moods.md`, `light-values.md`): night lighting
    rules (contrast not darkness; warm practicals 2000–3000 K against cool 7000–9000 K; lower
    saturation 0.7–0.85; turn lights on one at a time; three lights beat ten), and a grade order.
    This drives the V3 lighting studies.
  * `blender-compositing` (`scripts/composite.py`): the working Blender 5.3 compositor API
    (`scene.compositor_effects.new`, a `CompositorNodeTree` group with NodeGroupInput /
    `CompositorNodeHueSat` / `CompositorNodeGlare` with inputs set by socket name). Use for the
    final light desaturation, not bloom.
  * `roble3 blender-lighting`: practical-lamp night recipe (dark world 0.02/0.02/0.03, faint fill,
    max_bounces 16) and window-key recipe. Numbers are metre-scale; rescale for 1 BU = 25 cm.
  * `blender-materials`: volume-absorption glass and the `set_input` helper (already in use).
  * `blender-weather-fx` and `blender-texturing`: read, not yet used. The rain-on-glass approach
    used is the custom `rain_height.png` normal map instead; curvature-driven wear needs dense
    meshes or a baked curvature map.
* **Rejected**: all of `arjun988` (generic one-line notes, no recipes); image-to-3D / AI 3D
  generation skills (need paid APIs or logins, which the owner did not authorize); photogrammetry
  (no capture source).
* **Limits**: no skill covered knit structure, miniature-scale lighting, joinery or stop-motion
  look in any depth; those were built from first principles.

## 7. The V3 plan I was about to execute (pick up here)

Write `tools/blender/build_bench_v3.py` that imports `build_bench as bb` and `bench_v3_assets as
va`, reuses V2's frame (same coordinates, so V1/V2/V3 can be compared from the same camera) and
replaces or adds:

1. **Tall rain window in the back wall** (wall plane at y ≈ 0.46). Opening about x 0.12–0.42,
   z 0.40–1.0+ (taller than the ceiling line so it feels too tall). Cut it by deleting the
   `Wall_plaster` and `Wallpaper_strip_*` faces inside the rectangle (world coordinates) after
   `bb.build_wall`. Thick painted-wood sash frame with glazing bars and chipped paint, a cracked
   sill (the plant goes here), glass with `rain_height.png` as a normal map plus the shadow-ray
   trick, a crumpled-paper curtain on one side (Elliot's paper fabric), and outside a painted
   backdrop plane (rain-grey blue, a few soft distant windows) lit by a cold area light pushing
   in. The window light then backlights the jar, lamp and clock.
2. **Background shelving** left of the window above the table/bed (x −0.35…−0.02, z ≈ 0.62): one
   sagging plank on two iron brackets, designed books (`va.make_book`), a second labelled jar of
   iron, a framed photo (`photo_a.png`), a home-made trophy. It must support the shelf-collapse
   storyboard (shelf as a separate object with clean pivots).
3. **Wall dressing**: strongman poster moved fully into frame (fixes the crop), worn exercise
   calendar with crossed-out days beside the window, pinned photos (`photo_b.png`), training
   notes, damp line under the sill.
4. **Bed**: replace the side rail with a supported rail (fixes the slope); thicker rumpled duvet
   (cloth-sim, V2 blanket method, thicker solidify), then the **knitted throw** (`va.m_knit`,
   `displace_knit`, `add_fringe`) settled over the corner as the hero textile.
5. **Table**: lean the table a degree with `matchbox.png` box under the short leg (story joke);
   V2 boards stay (they review OK), add glue squeeze-out and a screw-repaired leg.
6. **Props**: V2 lamp base with the V3 shade (`va.make_shade`, delete `Lamp_shade_fabric` and trims
   from `bb.build_lamp`), lamp power raised so the pool visibly lights table, wall and bedding;
   V3 jar with iron fragments; scattered fragments on the table; V2 mug, note, pencil; clock
   (fix the black dial); dumbbell in the foreground; plant on the sill.
7. **Ceiling** plane at z ≈ 1.0, lowered over the frame top, in its own collection; back wall and
   ceiling in their own collections (`SET_WALL_BACK`, `SET_CEILING`) so they can be removed.
8. **Arthur scale proxy**: import `assets/meshes/arthur/*.ply` read-only into a collection
   `ARTHUR_PROXY` (hidden in final renders), render one scale-check view (sitting-height bed,
   reach to the lamp switch and shelf). Landmarks: eye z ≈ 0.884, shoulder 0.655, wrist 0.436.
9. **Cameras**: cinematic at Arthur's eye level or lower, longer lens (40–50 mm), foreground
   occlusion (a blurred bed-post knob or throw edge), focus on the jar or clock; macros at f/8
   with per-macro exposure and a small fill, so none is near-black.
10. **Lighting studies** (deliverable E): four cheap 25% / 32-sample variants: (a) lamp dominant,
    (b) window dominant, (c) balanced split (my bet), (d) balanced plus faint world volume for
    atmosphere. Contact sheet, choose with reasons in `docs/SET_BENCHMARK.md`.
11. **Reviews**: an independent Opus reviewer with real renders and the references, holistic
    first (section 3), and a technical reviewer for the macros. Fix, rerender, repeat. Keep each
    round in `renders/set/benchmark/v3_rN/` and log it in `docs/reviews/`.
12. **Deliverables A–J**, then `--save` the `.blend` (pack_all) and present to the owner. Do not
    restart full-room work (`build_apartment.py`) until the owner approves the benchmark.

## 8. Files and commands

* Blender: `%USERPROFILE%\Blender\blender-5.3.1-windows-x64\blender.exe`, Cycles OptiX, RTX 3060.
* Scale: 1 BU ≈ 25 cm of miniature; `MM` = 0.004 BU; +Z up.
* V2 scene: `"$BL" -b --factory-startup -P tools/blender/build_bench.py -- --render cine --res-pct 50 --samples 64 --out set/benchmark/previewN`
  (`--render all|macros|names`, `--light cinematic|neutral`, `--save`). Through the watchdog:
  `python tools/blender/safe_render.py --script build_bench.py --timeout-min 30 -- <args>`.
* Textures: `python tools/set/make_bench_textures.py` (V1/V2), `python tools/set/make_bench_v3_textures.py` (V3).
* Comparison sheet: `python tools/review/bench_compare.py RENDER_DIR OUT.png` (needs the owner's
  three photos in `docs/reference/miniature_refs/`, which only exist on the render PC).
* Earlier full-room work (paused): `tools/blender/build_apartment.py`, `set_materials.py`,
  `label_views.py`, `tools/review/draw_labels.py`, `tools/set/fetch_assets.py` (re-downloads the
  CC0 Poly Haven scans and the alarm clock into the git-ignored `assets/external/`),
  `tools/set/make_set_textures.py`, spec `docs/SET_APARTMENT.md`.
* **Not committed on purpose**: renders other than the V1/V2 cinematic frames and the V3 test
  bench (V1/V2 macros and the review zip are on the render PC under `renders/set/benchmark/`), the
  apartment `.blend` (`assets/blender/apartment_set.blend`, not approved), downloaded CC0 assets,
  third-party references.
