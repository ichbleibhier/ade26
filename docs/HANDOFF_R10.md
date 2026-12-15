# Handoff prompt: Arthur round 10 (paste this to the next lead agent)

You are taking over as LEAD on the Element 26 clay stop-motion ad, character "Arthur".
Repo: https://github.com/ichbleibhier/ade26 (public). The owner talks to you in chat and is
the final authority. Read AGENTS.md, then this file, then docs/R10_PIPELINE_DIAGNOSIS.md,
docs/reviews/R10_REVIEW_BRIEF.md and the reviews listed below, before changing anything.
LOOK at docs/reference/page01_img0.png (the approved concept art; it is the target).

## 0. Machine and safety (read first)

* Render PC: Windows 11, RTX 3060 12 GB (also drives the display; it hard-froze once under
  GPU overload), 32 GB RAM. Blender 5.3.1 portable:
  `C:\Users\ferby\Blender\blender-5.3.1-windows-x64\blender.exe` (run `-b --factory-startup -P script -- args`).
* **Work tree: `E:\ade26_arthur`, branch `claude/arthur-r10`** (moved off C: because C: is full).
  `C:\Users\ferby\Downloads\ade26` is a different checkout used by another session
  (branch `claude/apartment-set`): never touch it.
* **C: drive is nearly full (~1-2 GB free, it hit 0 once).** Write nothing large to C:.
  Set TEMP/TMP to `E:\tools3d\tmp` for heavy Python jobs. Ask the owner to free space on C:.
* **One GPU job at a time**, always inside the machine-wide lock `tools/render_lock.py`
  (file `~/.ade26_render.lock`; it auto-expires 45 min after its timestamp). A hard abort
  (os._exit) skips releasing it. At handoff time a stale lock from a dead Hunyuan run
  (pid 16924) may still exist: it expires on its own; deleting it needs the owner's OK
  (the permission system blocked an agent from deleting it).
* Review renders are Workbench only. Never turn on adaptive subdivision. Keep meshes under ~1.5M verts.
  Hunyuan inference: abort above 10.5 GB VRAM (watchdog in `E:\tools3d\work\infer*.py`).
* The owner may have their own Blender window open (seen: "Arthur_Interactive_Sculpt_Benchmark_v02",
  from Documents\ChatGPT). Leave it alone; it shares the GPU.

## 1. Owner rules (verbatim intent)

* No invented accuracy percentages. Never call anything finished without side-by-side renders
  against the reference. Iterate render -> compare -> fix.
* Do not start sets, animation or shots until the owner explicitly approves the character.
  (The owner DID ask, on 2026-12-15, to rig the generated model with cloth-sim clothes: that
  is character work and is allowed.)
* Work on `claude/<topic>` branches; update docs/CHARACTER_STATUS.md in the same commit as the work;
  **ask the owner before every push**. Do not change GitHub repo settings.
* No paid services. Ask before any new download (name, source, size). Public repo: never write the
  Windows username into committed files (use %USERPROFILE% or E: paths).
* Cost policy: Opus only where judgement decides quality (likeness work, reviews), Sonnet for
  well-specified jobs (installs, renders, rigs, tooling), Haiku for trivial checks. Quality wins.
* Round 10 directive from the owner: judge holistic likeness first ("does this look like the same
  character?"), gates A head blockout -> B facial identity -> C hair -> D body/hands -> E garments ->
  F materials -> G rig -> H integrated character. Competing candidates, same cameras, strongest
  render wins. Do not let lighting hide wrong geometry.

## 2. What happened (rounds 1-10)

* Rounds 1-9 built Arthur procedurally (numpy signed-distance "clay": ellipsoids, tubes, smooth
  unions -> marching cubes), reviewed per-feature by an Opus judge. Round 9 (git tag `arthur-r9`,
  commit e0df16b) passed most checklist rows but the OWNER REJECTED it: it does not look like Arthur
  (inflated, generic, ball nose, muzzle, bar brows, muscular). Why: docs/R10_PIPELINE_DIAGNOSIS.md.
  A fresh blind review agreed: docs/reviews/r10_baseline_review.md.
* Round 10 changed method:
  - Calibrated reference cameras (turntable: one camera at about -5 deg elevation, ~120 mm lens,
    character yaw front -8, threeq -40, side -104, back -199; the rear-3/4 view is unreliable):
    docs/reference/ref_cameras.json, tools/review/ref_camera.py (`make_camera(view)`),
    tools/review/calibrate_refs.py, ref_overlays.py.
  - Comparison tool for any PLY set through those cameras, side by side + silhouette overlays:
    `python tools/review/r10_sheets.py OUT part.ply ... --landmarks eyes.json --mode head|full|both`.
  - Image-to-3D with Tencent Hunyuan3D-2 (owner-approved downloads), installed at E:\tools3d
    (venv `E:\tools3d\venv`, code commit f8db6309, weights in `E:\tools3d\hy3dgen_models`,
    `HF_HUB_OFFLINE=1`, `C:\Users\ferby\tools3d` is a junction to E:). Models on disk:
    mini-turbo (single image), 2mv-turbo (multi-view), full v2-0 and full 2mv (40-50 steps).
    Scripts: `E:\tools3d\work\infer.py`, `infer_mv.py` (mv uses a patched recenter to keep scale).
    **LICENCE NOT CLEARED:** Tencent Hunyuan community licence (reported as restrictive; may exclude
    EU/UK/South Korea and limit commercial use). The owner must check it before generated geometry
    goes into the commercial ad. If it is not allowed, use the guides only as references.
  - Head candidates: C (from the single-view close-up guide, tools/sculpt/head_from_guide.py,
    4 passes) and D (from the multi-view head guide, tools/sculpt/head_mv.py, 2 passes). Notes:
    docs/reviews/r10_candC_notes.md, r10_candD_notes.md. Blind Gate A review of C: REJECT
    (docs/reviews/r10_gateA_review.md). Lesson learned the hard way: the RAW guide reads more like
    Arthur than our edits; every time features were replaced with primitives (sphere nose, torus ears,
    tube hair) it went generic again. Edit the guide surface minimally; revert any edit that reads
    less like the reference than the guide.
  - Last owner instruction: "use the model that [the generator] spits out, clean it up and fully rig
    it with cloth sim clothes". A lane started this (tools/genmodel/: align_head.py, build_parts.py,
    build_straps.py, common.py, fit_views.py, make_sheets.py; output assets/meshes/arthur_r10/genmodel/full_mv,
    renders/arthur/r10_genmodel/) and was STOPPED early at the owner's request: its scripts are
    unreviewed and probably incomplete. Read them before reusing.

## 3. Models that exist (all in E:\ade26_arthur unless stated)

| Asset | Where | State |
|---|---|---|
| Round-9 procedural character (all parts) | assets/meshes/arthur/*.ply, tag arthur-r9 | owner-rejected likeness; body silhouette was judged close |
| Round-9 packed .blend (rig, rest pose, cams) | assets/blender/archive/arthur_r9.blend (127 MB, git-ignored) | works, reopens cleanly |
| **full_mv.ply** (whole figure, multi-view turbo) | assets/external/hunyuan_guides/ | best body: right proportions from all sides, sleeves, straps, socks, boots, big hands; glove-like fingers, lumpy shorts, crude small head; one fused mesh |
| **head_mv.ply** (multi-view turbo head) | same | best skull, profile, ears and hair mass (separate strands); rough face, blob eyes |
| headsh_mv.ply | same | head+shoulders variant of head_mv |
| head_mv_full.ply (full 2mv model, octree 384) | same | generated, NOT yet rendered or reviewed |
| head_closeup.ply (mini turbo) | same | best early face read; tilted up; face-mask only, no skull back |
| **head_closeup_full_oldmask_o512.ply** (full model) | same | best close-up guide: better lid folds, bags, brow ridge; noisy hair cap |
| body_front / body_threeq / head_turnfront | same | single-view, superseded by full_mv |
| Candidate C head (+hair, eyes.json) | assets/meshes/arthur_r10/candC/ | clean, script-built; good front face in pass 2-4, weak profile; REJECTED at Gate A |
| Candidate D head (+hair, eyes.json) | assets/meshes/arthur_r10/candD/ | from head_mv; real eyeballs under heavy lids, rounded skull back; face too wide/puffy, nose a ball, hair too sparse after thinning, neck a cylinder |
| Inputs used for generation | `*_input*.png` beside the meshes; E:\tools3d\inputs, inputs_mv | masks from renders/arthur/refcrops/masks/ |

Renders that show all of this: renders/arthur/r10_guides/ (sheet_*.png, compare_*.png),
r10_candC/, r10_candD/ (`*_vs_ref.png`, sheets_*), r10_calibration/.

## 4. Lanes (how the work was split; keep using this pattern)

* **Lead (Opus, you):** decides, looks at every render next to the reference, writes briefs, never
  delegates the final judgement. Keep the lead's context small: let lanes render and report.
* **Image-to-3D lane (Sonnet):** owns E:\tools3d; runs Hunyuan under the lock with the VRAM watchdog;
  writes guides to assets/external/hunyuan_guides and sheets to renders/arthur/r10_guides.
* **Calibration / review-tools lane (Sonnet):** ref_cameras.json, ref_camera.py, r10_sheets.py,
  save_character.py, scene_audit.py.
* **Head lane (Opus):** builds head candidates as reproducible scripts; minimal-edit rule.
* **Genmodel lane (Opus):** turns full_mv into separated, clean, riggable parts (milestone 1:
  register, segment by projecting the reference colours through the calibrated cameras, separate
  clothes into thick shells with a hidden body underneath, feature-aware smoothing, remesh; render
  and STOP for lead review), then milestone 2: rig, cloth sim for sweater and shorts, test poses
  (bed-edge sit, standing, holding a pebble, dumbbell curl), a short test animation, packed .blend.
* **Blind reviewer (Opus, fresh each time):** gets only R10_REVIEW_BRIEF.md, the reference and the
  renders; no code, no earlier scores. Holistic verdict first, five biggest differences, automatic
  reject for wrong face or silhouette.
* Every lane: no commits, no pushes, no touching other lanes' files, report paths + honest
  assessment. The lead commits after review and asks the owner before pushing.

## 5. What to do next (in order)

1. Check C: free space and the render lock; ask the owner to free space on C:.
2. Ask the owner whether the Hunyuan licence is cleared for the ad (this decides whether generated
   geometry can ship).
3. Render and compare head_mv_full against head_mv (reference | old | new), and optionally run
   full_mv_full (full 2mv model, whole figure, octree 384, num_chunks 4000; stays under ~8.5 GB).
4. Restart the genmodel lane (brief in section 4) on the best full-body guide; review milestone 1
   yourself next to the reference; use the best head (candidate D or the full guide head, whichever
   reads more like Arthur); then milestone 2 (rig + cloth sim).
5. Head fixes still open (candidate D): long flat lower face (less jowl), pear nose with broad base,
   fuller tall hair fan of thin kinked strands (not sparse twigs, not sausages), neck curving into
   the collar, tilt about 13 deg level. Hair from the multi-view guide was the best hair so far.
6. Blind Gate A review, then owner review; record approval in docs/CHARACTER_STATUS.md.
7. Commit round-10 work (nothing of round 10 is committed yet: the working tree has it all
   untracked) with CHARACTER_STATUS.md updated; ask before pushing. Keep big binaries out of git
   (guide meshes are 15-30 MB each: commit only the ones in use, or keep them out and document
   how to regenerate).
