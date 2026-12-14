# Production plan and lanes

Approval gates come from the treatment: **character sculpt → room lighting → 5 s motion
test → full timed animatic → final render**. A lane may start only when the gate before
it is recorded as approved in `docs/CHARACTER_STATUS.md` (or the relevant status doc).

## Phase 1 — Arthur (current)

Model per lane follows the cost policy in `docs/HANDOFF.md` section 6: Opus only where
judgement decides quality, Sonnet for well-specified work, Haiku for trivial jobs. The
model column is the default for the lane; any lane may call an Opus subagent for one
hard decision, and small steps stay inline.

| Lane | Work | Files | Model | Owner |
|---|---|---|---|---|
| 0 Lead | art direction, likeness calls against the reference, briefs, owner reports | `docs/` | Opus | Claude (lead) |
| 1a Sculpt | shape fixes for the open items (decided by the lead) | `tools/sculpt/` | Opus decides, Sonnet runs re-sculpts and preview renders | Claude (lead) |
| 1b Look-dev | layered clay materials, lighting rigs | `tools/blender/clay_materials.py`, `build_arthur.py` | Opus judges; Sonnet runs parameter sweeps | Claude (lead) |
| 1c Expressions | sculpt 9 replacement faces, render the expression sheet | `arthur_sculpt.py` `EXPRESSIONS` | Sonnet runs the batch; Opus reviews the acting read | open |
| 1d Rig | make `--rig` pass its self-test, tune the 4 test poses | `tools/blender/rig_arthur.py`, `poses.py` | Sonnet; Opus only for deformation-quality calls | open |
| 1e Review (likeness) | independent comparison of renders vs the reference image | `docs/reviews/` | Opus (fresh context, no access to code) | reviewer agents |
| 1f Review (technical) | artifacts, missing files, sheet completeness, flicker, render logs | `docs/reviews/` | Sonnet | reviewer agents |
| 1g Sheets + delivery | `compare.py`, `make_sheets.py`, `comparison_sheet.py`, packed `.blend` | `tools/review/` | Sonnet (Haiku for file checks) | open |

Phase 1 deliverables (treatment section 12 of the owner's reconstruction brief):
comparison sheet, turnaround, face sheet, material sheet, expression sheet, cinematic
tests (bed edge, standing in apartment, holding a pebble, dumbbell curl), editable .blend.

## Phase 2 — sets and props (blocked until the character is approved; lane 2a started early on the owner's instruction, see `docs/SET_APARTMENT.md`)

| Lane | Work | Model | Suggested owner |
|---|---|---|---|
| 2a Apartment | crooked walls, rain window, bed, floorboards, lamps, shelf, rug, calendar, poster | Sonnet builds; Opus approves layout and lighting | **Claude (claimed 2026-12-13, branch `claude/apartment-set`, owner asked in chat; spec `docs/SET_APARTMENT.md`)** |
| 2b Gym corner | bench, dumbbells, mirror in the same handmade world | Sonnet | Codex / Claude |
| 2c Props | jars, iron pebbles (rigid bodies), bucket, tweezers, alarm clock | Sonnet | second Claude |
| 2d Phone | real Element 26 UI from the ShowcaseE26 repo (Record Book), screen emission | Sonnet; verify every number shown | second Claude |

## Phase 3+ — animatic, shots, sound, delivery

To be broken into lanes after the room lighting approval. Default models: animatic
timing and acting Opus; shot setup, simulations and batch renders Sonnet; sound
editing Sonnet with Opus for the final mix judgement; encodes and format delivery Haiku.
