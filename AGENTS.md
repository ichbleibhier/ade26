# Working rules for every agent (Claude, Codex, others)

This repo is shared by several AI agents and the owner. Read this file, then
`docs/CHARACTER_STATUS.md` and `docs/PRODUCTION_PLAN.md`, before changing anything.

## Authority

1. The owner's instructions in chat.
2. The approved concept art in `docs/reference/` — the authoritative design. Do not
   reinterpret Arthur into a generic cartoon character.
3. `docs/CREATIVE_BRIEF.md`, `docs/ARTHUR_REFERENCE_ANALYSIS.md`, `docs/LOOKDEV.md`.

## Gates

* **Do not start sets, animation or shots until the owner has explicitly approved the
  character.** Record the approval (date, what was approved) in `docs/CHARACTER_STATUS.md`.
* Never claim reference accuracy you have not shown. No invented similarity percentages.
  Every likeness claim needs a side-by-side render against the reference.
* Never present a first pass as finished. Iterate: render → compare → fix → repeat.
* Reviews use real renders and the real reference image, never descriptions of code.

## How the character is built

Everything is procedural and reproducible from scripts; do not hand-edit generated files.

* Geometry: `tools/sculpt/arthur_sculpt.py` (signed-distance "clay" pieces fused with
  smooth unions, then meshed). Change shapes here, re-run, never edit the PLYs.
* Materials: `tools/blender/clay_materials.py`. Keep everything object-space and
  deterministic so nothing flickers between frames.
* Assembly / lighting / cameras / renders: `tools/blender/build_arthur.py`.
* Expressions are replacement faces (`--expression NAME` → `assets/meshes/arthur/expr_NAME/`),
  like swapping sculpted faces on a real puppet.

## Branches and commits

* `main` holds reviewed work. Work on a branch named `<agent>/<topic>`
  (e.g. `codex/apartment-set`, `claude/arthur-rig`) and merge only after a render review.
* Small, focused commits; message says what changed and why.
* Keep large binaries out of git unless they are deliverables. Generated meshes
  (`assets/meshes/**.ply`) are committed so other agents can render without re-sculpting;
  `.blend` deliverables are committed only at approval milestones.
* Update `docs/CHARACTER_STATUS.md` (or the relevant status doc) in the same commit as
  the work it describes, including known limitations.

## Lanes (who does what) — see docs/PRODUCTION_PLAN.md

Claim a lane in the plan before starting it, so two agents never edit the same files.
