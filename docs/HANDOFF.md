# Handoff: lead agent for the Element 26 clay ad

Start here if you are taking over as lead. Read in this order: this file, `AGENTS.md`,
`docs/CHARACTER_STATUS.md`, `docs/PRODUCTION_PLAN.md`, `docs/ARTHUR_REFERENCE_ANALYSIS.md`,
`docs/LOOKDEV.md`, then look at `docs/reference/page01_img0.png` (the authoritative design).

Last updated: 2026-12-14 by Claude (Opus), branch `claude/arthur-v2-iteration`.

## 0. Read this first: how the work is done now

Arthur is iterated in **review rounds** run by a lead (Opus) with Sonnet lanes and an
independent Opus judge that sees only images. The full method, commands, round
checklist, judge brief template and every pitfall hit so far are in
**`docs/REVIEW_LOOP.md`**. Lane rules: `docs/reviews/LANE_RULES.md`. Judge brief:
`docs/reviews/HEAD_REVIEW_BRIEF.md`. Latest verdict: `docs/reviews/review_r7.md`.

Your first round: read `review_r7.md`, split its REJECT rows by file owner (table in
`REVIEW_LOOP.md` section 2), spawn the lanes (Sonnet) and a fresh judge (Opus, give it
the brief file and the reference, never code), fix, render `review_r8`, judge, repeat.
Subagents from the previous session do not carry over: start new ones with the brief
files above; `review_r7.md` gives them everything they need.

## 1. Where things stand

* **Phase 1 (Arthur) is in progress and NOT approved.** Nothing in phase 2+ (sets,
  animation, shots) may start until the owner approves the character in chat. Record the
  approval in `docs/CHARACTER_STATUS.md`.
* After 7 judge rounds: 16 of 22 head rows and 7 of 14 body rows approved. What is left,
  in priority order, is in `docs/CHARACTER_STATUS.md` ("Still rejected").
* The owner's rules: no made-up accuracy percentages; nothing is "finished" without
  side-by-side renders against the reference; work on `claude/<topic>` (or
  `<agent>/<topic>`) branches; update `CHARACTER_STATUS.md` in the same commit as the work;
  **ask the owner before pushing**. The owner wants the model "very premium" and
  "absolutely perfect" against the reference, cleaned up every iteration (no jaggies,
  crumbs, gaps), and judged by an independent reviewer that says exactly what to change.
* Worktree: on the render PC this branch is checked out at `E:\ade26_arthur` (moved off the full C: drive)
  (a git worktree). `Downloads\ade26` is on `claude/apartment-set`, owned by another
  session: do not touch it.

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

# sculpt (pure Python). Parts: head hair body_skin sweater shorts socks boots suspenders.
# Iterate at --res-scale 1.3 (faster), final at full resolution (no flag).
python -u tools/sculpt/arthur_sculpt.py --parts head,hair --res-scale 1.3
python -u tools/sculpt/arthur_sculpt.py --parts head,hair
python -u tools/sculpt/arthur_sculpt.py --expression determined --parts head,hair
# every sculpt runs tools/sculpt/mesh_clean.py (crumb removal + Taubin smoothing); --no-clean skips it

# the review set (Workbench clay, takes the machine-wide render lock)
S=renders/arthur/review_r8
python tools/review/head_compare.py $S && python tools/review/head_sheets.py $S \
  && python tools/review/defect_check.py $S && python tools/review/body_compare.py $S \
  && python tools/review/pose_compare.py $S

# quick Workbench preview of any parts
python tools/review/clay_preview.py OUT_PREFIX "0,0,0.5" 2.9 85 1400 \
  C:/abs/path/assets/meshes/arthur/head.ply@0.8,0.7,0.6 --views front,side

# Cycles look-dev renders (materials; not used in the geometry loop yet)
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --render turnaround --res-pct 50 --samples 48 --no-disp
```

Full-resolution sculpt times on this PC: head ~12.5 min, hair ~4, body_skin ~2.5,
sweater ~1, the rest under 1 each.

## 4. Code map (what lives where)

| File | What |
|---|---|
| `tools/sculpt/arthur_sculpt.py` | entry point; body, sweater, shorts, suspenders, socks; meshing; landmarks.json |
| `tools/sculpt/arthur_dims.py` | shared dimensions: joints (SHOULDER/ELBOW/WRIST), eyes, `HEAD_OFFSET`, `HEAD_SCALE` 0.87, `HEAD_PIVOT`, `HEAD_LIFT`, `head_to_world()` / `world_to_offset()` |
| `tools/sculpt/parts_head.py` | head, face, lids, mouth (`MOUTH_Z`, `CORNER_LIFT`), ears, brows, hair strands |
| `tools/sculpt/parts_hands.py` | hands (sculpted into body_skin) |
| `tools/sculpt/parts_boots.py` | boots, socks |
| `tools/sculpt/sdf.py`, `mesh_clean.py` | SDF primitives and smooth booleans; post-mesh cleanup |
| `tools/review/*` | review sheets (section 3), `ref_masks.py`, `validate.py`, `side_by_side.py` |
| `tools/render_lock.py`, `tools/blender/safe_render.py` | one-render-at-a-time lock; GPU/RAM watchdog for Cycles |
| `tools/blender/rig_arthur.py`, `poses.py` | rig (capsule weights + smoothing), "rest" and test poses |
| `tools/blender/build_arthur.py`, `clay_materials.py` | Cycles assembly, materials, lights, cameras |
| `docs/reference/ref_landmarks.json` | reference landmarks on the front crop (±2 px) |

## 5. Next steps, in order

1. Run review round 8 on `review_r7.md`'s top 5 (see `CHARACTER_STATUS.md`). Keep going
   until the judge approves every row; the owner asked for this loop explicitly.
2. Run the rig self-test (`build_arthur.py --rig`) and fix the skinning faults the judge
   listed for the posed sheets.
3. Then materials: judge `clay_materials.py` on Cycles renders (one render at a time,
   preview settings first), then the 8 non-neutral expressions.
4. Deliverables: comparison sheet, turnaround, face, material, expression sheets,
   cinematic tests, packed `.blend`. Fix the two `build_arthur.py` gaps in
   `CHARACTER_STATUS.md` first (suspenders source, face cameras ignoring the head scale).
5. Present to the owner with side-by-sides and an honest limitations list. Wait for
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
