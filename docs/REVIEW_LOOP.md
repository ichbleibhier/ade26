# How Arthur is iterated: the lead, the lanes and the independent judge

This is the working method used from 2026-12-13 to 2026-12-14 on
`claude/arthur-v2-iteration` (rounds 1-7). A new lead should run the same loop. It is
what moved the head from 0/22 approved rows to most of them, and the body from a generic
figure to Arthur's costume, while keeping cost down.

## 1. The loop, in one picture

```
            +-------------------------------------------------------------+
            |                                                             |
   render the review set  -->  independent judge (Opus, images only)     |
   (head + body sheets)        writes docs/reviews/review_rN.md:          |
            ^                  APPROVE/REJECT per row + exact changes     |
            |                               |                             |
            |                               v                             |
   lead checks every sheet      lead splits the REJECT rows by file:      |
   BEFORE the judge sees it     head/hair = lead, body = Sonnet lanes     |
   (own faults fixed first)                 |                             |
            ^                               v                             |
            +----- lanes report -----  lanes fix, render, self-check -----+
```

One round = render set -> judge -> fixes in parallel -> render set. Repeat until every
row is APPROVE, then present to the owner (the owner, not the judge, approves).

## 2. Roles and models (cost policy: `docs/HANDOFF.md` section 6)

| Role | Model | Owns | Notes |
|---|---|---|---|
| Lead | Opus (main session) | head and hair (`tools/sculpt/parts_head.py`, `arthur_dims.py` head constants), review tools, briefs, owner reports | Decides likeness, writes every lane brief, looks at every render before the judge does. |
| Judge | Opus subagent, kept alive across rounds within a session (resume it each round); a new session starts a fresh one from the brief file | `docs/reviews/review_rN.md` | Sees ONLY images: the reference and the renders. Never code. Brief: `docs/reviews/HEAD_REVIEW_BRIEF.md` (covers head AND body, 36 rows). |
| Clothing lane | Sonnet subagent | `arthur_sculpt.py`: `sweater_body`, `sweater_parts`, `shorts_parts`, `strap_paths`, `suspenders_parts`, `body_skin_parts` (arm cones); `arthur_dims.py`: `SHOULDER/ELBOW/WRIST` only | Runs the final full-resolution `body_skin` sculpt LAST, after the hands lane, because `body_skin` contains the hands. |
| Hands lane | Sonnet subagent | `tools/sculpt/parts_hands.py` | Iterates at `--res-scale 1.3`; never runs the full-res `body_skin`. |
| Boots lane | Sonnet subagent | `tools/sculpt/parts_boots.py` (boots and socks) | |
| Rig lane | Sonnet subagent | `tools/blender/rig_arthur.py`, `poses.py`, `tools/review/pose_compare.py` | Rest pose (stance) lives in the rig, not the sculpt. |

Rules every lane follows: `docs/reviews/LANE_RULES.md` (own files only, no commits, no
pushes, Workbench previews only, iterate at least twice, report what is met and not met,
no percentages). The lead commits.

Why this split: likeness calls (does it look like Arthur?) need the strongest judgement,
so the lead and the judge are Opus. The lanes get exact, measurable instructions taken
from the judge's report, so Sonnet does them well and cheaply. Lanes edit disjoint files,
so they run in parallel without conflicts.

## 3. The review set (what the judge sees)

Rendered by these scripts, in this order, into `renders/arthur/review_rN/`:

```bash
S=renders/arthur/review_rN
python tools/review/head_compare.py $S   # 01_front, 02_threeq, 03_side (ref | with hair | no hair)
python tools/review/head_sheets.py  $S   # 04 head silhouette, 05 landmarks (+landmarks.json),
                                         # 06 hair silhouette, 07/08 neutral renders, 09 eyes, 10 mouth
python tools/review/defect_check.py $S   # defects_closeups.png + defects.md (crumbs, eye gaps, spikes)
python tools/review/body_compare.py $S   # 11-14 full figure front/threeq/side/back, 15 overlay,
                                         # 16 hands, 17 boots, 18 clothing
python tools/review/pose_compare.py $S   # 19-22 the rigged figure in the "rest" pose (stance row)
```

All are Workbench clay renders with flat per-material colours (geometry only; materials
are judged later). They take the machine-wide render lock (`~/.ade26_render.lock`,
`tools/render_lock.py`), so only one Blender job runs at a time.

`head_sheets.py` fits the render to the reference with a similarity transform on the
eyes, nose, mouth and chin (`docs/reference/ref_landmarks.json`, front crop 200 px wide,
reference points ±2 px). The landmark residuals in `landmarks.json` are therefore in
reference-crop pixels and framing cancels out.

## 4. Running a round (lead checklist)

1. **Render the set** (commands above). Sculpt first if meshes changed:
   `python -u tools/sculpt/arthur_sculpt.py --parts head,hair --res-scale 1.3` while
   iterating (about 8 min), no `--res-scale` for finals.
2. **Look at the sheets yourself before the judge.** Every round so far the lead caught
   at least one of its own faults (black eyes from a too-big pupil marker, bead-tipped
   hair, a clipped arm slab, a measurement bug). Fix those first; do not spend a judge
   round on a known fault.
3. **Send the round to the judge** with: the folder, what changed since the last round,
   what the lanes flagged as not met, and any owner overrides. Ask for the full table,
   exact changes for every REJECT, top 5, written to `docs/reviews/review_rN.md`.
   Template:
   > Round N. Same brief and references. New renders: renders/arthur/review_rN (01-22,
   > landmarks.json, defects_closeups.png, defects.md). Look at every file fresh.
   > Since round N-1: <list>. Lanes flagged: <list>. Owner overrides: chin projects
   > forward; ears slightly wider than tall; the reference front is slightly turned, so
   > no left/right ear offsets. Return the full table (head and body rows), exact changes
   > for every REJECT, top 5. Write to docs/reviews/review_rN.md.
4. **Split the REJECT rows by file owner** and send each lane its rows, quoting the
   judge's numbers converted to world units (figure height = 1.0 world; in the full-figure
   sheets ~980 px = 1 figure height, so 1 px ≈ 0.001 world; in the head crop 1 px ≈ 0.003
   head-local units). Tell lanes what other lanes are changing at the same time.
5. **Do the head/hair rows yourself** in `parts_head.py`.
6. When all lanes report, render the next set (step 1).

## 5. Things that went wrong, so you do not repeat them

* **Measurement bugs look like sculpt failures.** For three rounds the mouth landmark was
  hard-coded to an old height (it never followed the sculpt), so the judge kept saying
  "the mouth did not move". Later the chin search picked up the neck. If a number does
  not change after a fix, check the tool before the sculpt. Mouth height now comes from
  `parts_head.MOUTH_Z`, corners from `CORNER_LIFT`.
* **Head transform.** The head is sculpted in head-local space, then offset
  (`HEAD_OFFSET`), scaled 0.87 about `HEAD_PIVOT` and lifted by `HEAD_LIFT` (review r5:
  head 1/7 too big; r6: head 1 eye too low). Anything that places things on the head in
  world space MUST use `arthur_dims.head_to_world()` (eyes, landmarks, review tools,
  `landmarks.json`). `world_to_offset()` undoes the scale for measuring.
* **Lanes stepping on each other.** The hands lane's wrist flare ran up the tilted hand
  axis and made a slab beside each forearm, clipped flat by the `body_skin` grid bounds.
  The clothing lane's cuffs then intersected the thick forearms. Tell each lane what the
  neighbouring lanes change, and look at the combined figure before the judge does.
* **Numbers in the brief must be checked.** The lead once gave a sock-top height of
  0.178 that was wrong (it is ~0.22 at the max vertex); a lane caught it. Measure from the
  PLYs, not memory.
* **The judge can be wrong too.** In round 1 it asked for low brows, then corrected
  itself in round 2. When its request conflicts with the owner's directive (chin forward,
  ears wider than tall), the owner wins; tell the judge so in the next brief.
* **Comments merged into code lines** by scripted edits caused two SyntaxErrors. After a
  scripted edit, `python -c "import ast; ast.parse(open(p).read())"` before sculpting.
* **One heavy job at a time.** A Cycles adaptive-subdivision macro render hard-froze the
  PC (`docs/HANDOFF.md` section 2). Review renders are Workbench only. Parallel Python
  sculpts (CPU) were fine on 32 GB RAM; Blender jobs queue on the lock.
* **Usage limits stop subagents mid-task.** Their work is saved; resume each with a
  SendMessage ("the limit has reset, continue") rather than starting new agents.

## 6. Where the judge's history is

`docs/reviews/head_review_r1.md`, `review_r2.md` ... `review_r7.md`. Read the latest in
full; skim the earlier ones only for context (each round re-judges everything fresh).
