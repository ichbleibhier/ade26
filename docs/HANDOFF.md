# Handoff: lead agent for the Element 26 clay ad

Start here if you are taking over as lead. Read in this order: this file, `AGENTS.md`,
`docs/CHARACTER_STATUS.md`, `docs/PRODUCTION_PLAN.md`, `docs/ARTHUR_REFERENCE_ANALYSIS.md`,
`docs/LOOKDEV.md`, then look at `docs/reference/page01_img0.png` (the authoritative design).

Last updated: 2026-12-13 by Claude (Opus), branch `claude/arthur-v2-iteration`.

## 1. Where things stand

* **Phase 1 (Arthur) is in progress and NOT approved.** Nothing in phase 2+ (sets,
  animation, shots) may start until the owner approves the character in chat. Record the
  approval in `docs/CHARACTER_STATUS.md`.
* The v1 model was rejected. v2 is mid-iteration. See the status table in
  `docs/CHARACTER_STATUS.md` for each item, including what is untested.
* The owner's rules: no made-up accuracy percentages; nothing is "finished" without
  side-by-side renders against the reference; work on `claude/<topic>` (or
  `<agent>/<topic>`) branches; update `CHARACTER_STATUS.md` in the same commit as the work;
  **ask the owner before pushing**.

## 2. Render machine

| Item | Value |
|---|---|
| OS | Windows 11, 32 GB RAM |
| GPU | NVIDIA GeForce RTX 3060, **12 GB VRAM**, also drives the display |
| Blender | 5.3.1 portable: `%USERPROFILE%\Blender\blender-5.3.1-windows-x64\blender.exe` (SHA-256 verified) |
| Cycles device | OptiX works (`build_arthur.py` picks OptiX, then CUDA). The HIP warning at startup is harmless. |
| Python | 3.12 with `requirements.txt` installed |

### Render safety (read before rendering)

On 2026-12-13 the PC **hard-froze and had to be power-cycled** while rendering the 180 mm
sweater macro with Cycles adaptive subdivision at 5 levels and 1 px dicing. Each level
multiplies triangles by 4 and the dicing happens in system RAM first, so a macro view can
explode to tens of millions of triangles. Because the same GPU drives the display, a
stalled GPU takes the whole desktop with it.

Rules since then:

1. Adaptive subdivision is **off by default** (`--adaptive` opts in). True displacement
   still runs on the dense sculpted vertices (~0.3 mm real per edge), which is enough for
   full-figure and medium views.
2. If you try `--adaptive`: full-figure views only first, `--max-subdiv 2`, `--dice 2`
   (the defaults), and watch `nvidia-smi -l 2` in another terminal. Never on the 180 mm
   macros until a medium view has rendered with VRAM headroom.
3. **One Blender render at a time.** Do not start two Blender processes, and do not
   render while another heavy job (sculpting at full resolution) is running.
4. Preview first, cheaply: `--res-pct 50 --samples 48 --no-disp`. Full quality
   (`--samples 192`, displacement on) only for review and milestone renders.
5. Long renders run in the background with a timeout. If a render produces no image in
   ~5 minutes for a single view at preview settings, stop it rather than wait.

## 3. How to run things

```bash
BLENDER="$USERPROFILE/Blender/blender-5.3.1-windows-x64/blender.exe"

# sculpt (pure Python, ~11 min for all parts on this PC; one part: --parts boots)
python tools/sculpt/arthur_sculpt.py
python tools/sculpt/arthur_sculpt.py --parts head,hair,body_skin,boots
python tools/sculpt/arthur_sculpt.py --expression determined --parts head,hair

# render (technical light by default; --light cinematic for mood)
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --render turnaround --res-pct 50 --samples 48 --no-disp
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --render turnaround,face,material

# rig self-test, test poses, packed editable .blend
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --rig
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --light cinematic --pose bed_edge --render pose_bed_edge
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --faces --save

# compare with the reference (per-view crops are in renders/arthur/refcrops/)
python tools/review/compare.py renders/arthur/refcrops/ref_front.png renders/arthur/v2/turn_front.png out.png --guides
python tools/review/make_sheets.py renders/arthur/v2 renders/arthur/v2/sheets
```

Sculpt timings on this PC (full resolution): head 3.5 min, hair 3.3, body+hands 2.5,
sweater 1, shorts/socks/boots under 1 each.

## 4. What changed on `claude/arthur-v2-iteration` and its test state

| Change | Files | State |
|---|---|---|
| Full-resolution re-sculpt of every part with the **original** script (the committed meshes had been a mix of preview and full) | `assets/meshes/arthur/*.ply` | done, committed as the baseline. Not yet rendered. |
| Per-view reference crops (front, three-quarter, side, back, rear three-quarter, close-up) | `tools/review/ref_crops.py`, `renders/arthur/refcrops/` | done |
| Adaptive subdivision: opt-in flag with safe caps (see Render safety) | `build_arthur.py` | done; adaptive itself not yet tested on this GPU |
| Open item fixes in the sculpt: pressed grooves between fingers, thinner (r 2.9–4.3 mm vs 4.2–6.6) and more splayed hair, 112 strands, finer hair grid, heavier/thicker lids on every expression, chunkier boots (thicker sole, bigger toe, wider shaft) | `arthur_sculpt.py` | **written, not yet sculpted or rendered.** Re-sculpt `head,hair,body_skin,boots`, then render and compare. |
| Material fixes: earthy terracotta nose, near-black boots, lumpier knit (per-loop heights, coarse yarn grain, more displacement) with grime blotches | `clay_materials.py` | **written, not yet rendered** |
| Finger joint positions exported for the rig | `arthur_sculpt.py` (`landmarks.json` → `hands`) | written; appears in landmarks after the next sculpt |
| Rig rewrite: finger bones from the sculpt's joints, capsule-distance weights in numpy, IK with auto-solved pole angles (off by default), curl drivers, eye aim, replacement-face swap by `head["face"]`, self-test, Blender 5 stepped-key helper | `rig_arthur.py`, `build_arthur.py --rig/--faces` | **written, never run** |
| Cinematic test poses + stand-in blocking props (bed block, floor, wall, pebble, dumbbell) | `tools/blender/poses.py`, `--pose` | **written, never run**; pose angles will need tuning by eye |

## 5. Next steps, in order

1. Re-sculpt the changed parts: `--parts head,hair,body_skin,boots` (~10 min).
2. Preview turnaround + face at half resolution, compare every view with
   `compare.py` against `renders/arthur/refcrops/`. Fix and repeat. Open items from the
   owner: finger separation, lumpier grimy knit, darker chunkier boots, thinner more
   splayed hair, heavier lids, terracotta nose.
3. Independent reviews (see the lane table): give reviewers the real reference image and
   the real renders, never code descriptions. Store their reports in `docs/reviews/`.
4. Sculpt the 8 non-neutral expressions (`--expression NAME --parts head,hair`, ~7 min
   each) and render the expression sheet with `--expr NAME --render expr`.
5. Run `--rig`, fix until the self-test passes, then the four `--pose` tests.
6. Deliverables: comparison sheet (`tools/review/comparison_sheet.py`), turnaround, face
   sheet, material sheet, expression sheet, cinematic tests, rig test, packed `.blend`.
7. Present to the owner with side-by-sides and an honest limitations list. Wait for
   approval before any phase 2 work.

## 6. Cost policy: lanes and models

The owner wants the whole film made cost-efficiently, **with quality winning whenever
the two conflict**. Choose the model per action, not just per lane:

* **Opus**: only where judgement decides quality: likeness and design decisions against
  the reference, look-dev (materials, lighting), sculpt shape fixes, the final review
  before showing the owner, debugging hard failures, animation timing and acting.
* **Sonnet**: well-specified work: running scripts and renders, re-sculpts, building
  sheets, parameter sweeps that someone else will judge, rig implementation against
  the self-test, docs and status updates, technical (non-likeness) checks.
* **Haiku**: trivial mechanical jobs: file moves, format conversions, batch encodes,
  checksum and file-presence checks.
* A Sonnet lane may call an Opus subagent for one genuinely hard decision.
* Small steps stay inline in the current session: a subagent's cold start costs more
  than it saves for a few tool calls.
* Spend renders, not tokens: preview at low settings, render full quality only for
  reviews and milestones, batch views into one Blender run.
* Pass this policy on in every brief you write for another session or subagent.

The lane table with each lane's model is in `docs/PRODUCTION_PLAN.md`.

## 7. Known pitfalls

* Adaptive subdivision froze the PC (section 2).
* `build_arthur.py` reads meshes from `assets/meshes/arthur/`; do not render while the
  sculpt is writing there (a half-written PLY fails to import). Copy to a snapshot or wait.
* The sculpt prints nothing while a part is meshing. Watch the PLY timestamps instead.
* Blender 5.x removed `Action.fcurves` on layered actions; `rig_arthur.set_stepped`
  handles both.
* The reference is a generated concept image: hidden areas (back of head, soles) are
  reconstructed to stay consistent with what is visible. Do not "correct" it into a
  generic cartoon.
