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
| 0 Lead | art direction, likeness calls, head and hair sculpt, briefs, owner reports, commits | `docs/`, `parts_head.py`, head constants in `arthur_dims.py`, review tools | Opus | lead |
| 1a Clothing | sweater, collar, shorts, suspenders, arm cones, joint positions; runs the final full-res `body_skin` | `arthur_sculpt.py` (clothing functions), `SHOULDER/ELBOW/WRIST` in `arthur_dims.py` | Sonnet | lane agent |
| 1b Hands | hand shape (sculpted into `body_skin`) | `tools/sculpt/parts_hands.py` | Sonnet | lane agent |
| 1c Boots | boots and socks | `tools/sculpt/parts_boots.py` | Sonnet | lane agent |
| 1d Rig | rig, skinning, rest pose, test poses, posed review sheets | `rig_arthur.py`, `poses.py`, `tools/review/pose_compare.py` | Sonnet; Opus only for deformation-quality calls | lane agent |
| 1e Judge | independent likeness review of the rendered sheets vs the reference, 36 rows, exact changes | `docs/reviews/review_rN.md` | Opus (images only, never code) | reviewer agent |
| 1f Look-dev | layered clay materials, lighting (after geometry passes) | `clay_materials.py`, `build_arthur.py` | Opus judges; Sonnet runs sweeps | open |
| 1g Expressions | 9 replacement faces, expression sheet | `EXPRESSIONS` in the sculpt | Sonnet runs; Opus reviews the acting | open |
| 1h Sheets + delivery | comparison sheet, turnaround, packed `.blend` | `tools/review/` | Sonnet (Haiku for file checks) | open |

How the lanes, the judge and the lead work together each round: `docs/REVIEW_LOOP.md`.

Phase 1 deliverables (treatment section 12 of the owner's reconstruction brief):
comparison sheet, turnaround, face sheet, material sheet, expression sheet, cinematic
tests (bed edge, standing in apartment, holding a pebble, dumbbell curl), editable .blend.

## Phase 2 — sets and props (blocked until the character is approved)

| Lane | Work | Model | Suggested owner |
|---|---|---|---|
| 2a Apartment | crooked walls, rain window, bed, floorboards, lamps, shelf, rug, calendar, poster | Sonnet builds; Opus approves layout and lighting | Codex / Claude |
| 2b Gym corner | bench, dumbbells, mirror in the same handmade world | Sonnet | Codex / Claude |
| 2c Props | jars, iron pebbles (rigid bodies), bucket, tweezers, alarm clock | Sonnet | second Claude |
| 2d Phone | real Element 26 UI from the ShowcaseE26 repo (Record Book), screen emission | Sonnet; verify every number shown | second Claude |

## Phase 3+ — animatic, shots, sound, delivery

To be broken into lanes after the room lighting approval. Default models: animatic
timing and acting Opus; shot setup, simulations and batch renders Sonnet; sound
editing Sonnet with Opus for the final mix judgement; encodes and format delivery Haiku.
