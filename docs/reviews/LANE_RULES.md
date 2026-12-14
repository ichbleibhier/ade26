# Rules for lane agents (all rounds)

* Work ONLY in the worktree `%USERPROFILE%\Downloads\ade26_arthur` (branch
  claude/arthur-v2-iteration). Never touch `%USERPROFILE%\Downloads\ade26` (another
  session owns it). Do not commit, push, or switch branches. The lead commits.
* Edit only the files your lane owns (listed in your task). Do not edit
  `tools/sculpt/arthur_dims.py`, `tools/sculpt/parts_head.py`, `tools/sculpt/sdf.py`,
  `tools/sculpt/mesh_clean.py` or any review tool except where your task says so. If you
  need a change there, say so in your report.
* Geometry is procedural (signed-distance clay, see `tools/sculpt/sdf.py`). Change shapes
  in code and re-run; never hand-edit PLYs. Sculpt only your parts:
  `python -u tools/sculpt/arthur_sculpt.py --parts <yours> --res-scale 1.3` while
  iterating (faster), then once at full resolution (no --res-scale) at the end. Every
  sculpt runs the clean-up pass automatically.
* Render safety: ONE Blender render at a time on this PC; the review tools take a
  machine-wide lock, so just call them and wait. Use only Workbench previews:
  `python tools/review/clay_preview.py OUT_PREFIX "cx,cy,cz" DIST 85 RES part.ply@r,g,b ... --views front,threeq,side,back --elev -3`
  (all PLYs in `assets/meshes/arthur/`; world units: figure height 1.0, z up, the figure
  faces -y). Never start Cycles renders. Never enable adaptive subdivision.
* Compare against the reference with your own eyes using the Read tool on images:
  `renders/arthur/refcrops/ref_front.png`, `ref_threeq.png`, `ref_side.png`,
  `ref_back.png` (200 px wide crops of `docs/reference/page01_img0.png`, the approved
  design) and `docs/reference/page01_img0.png` itself. The reference is authoritative.
* Iterate: render -> compare -> fix, at least twice, until the reviewer's points for your
  lane are visibly met. Check for construction faults in close-ups (gaps, floating
  pieces, spikes, slits, drips, jaggies). Put your iteration renders under
  `renders/arthur/lanes_rN/<lane>/` (N = the round).
* Report at the end: what you changed (file, function), the before/after render paths,
  which reviewer points are met, which are not and why. No similarity percentages.
