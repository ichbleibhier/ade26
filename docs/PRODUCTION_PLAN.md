# Production plan and lanes

Approval gates come from the treatment: **character sculpt → room lighting → 5 s motion
test → full timed animatic → final render**. A lane may start only when the gate before
it is recorded as approved in `docs/CHARACTER_STATUS.md` (or the relevant status doc).

## Phase 1 — Arthur (current)

| Lane | Work | Files | Owner |
|---|---|---|---|
| 1a Sculpt | silhouette, head/face, hands, clothing, hair | `tools/sculpt/` | Claude (lead) |
| 1b Look-dev | layered clay materials, macro tests, lighting rigs | `tools/blender/clay_materials.py`, `build_arthur.py` | Claude (lead) |
| 1c Expressions | 9 replacement faces + expression sheet | `arthur_sculpt.py` `EXPRESSIONS` | Claude (lead) |
| 1d Rig | armature, finger controls, eyelid/eye controls, face swap, IK feet/hands, stepped (on twos) | `tools/blender/rig_arthur.py` (new) | open |
| 1e Review | independent reviews: geometry, likeness, materials, cinematography | `docs/reviews/` | reviewer agents |

Phase 1 deliverables (treatment section 12 of the owner's reconstruction brief):
comparison sheet, turnaround, face sheet, material sheet, expression sheet, cinematic
tests (bed edge, standing in apartment, holding a pebble, dumbbell curl), editable .blend.

## Phase 2 — sets and props (blocked until the character is approved)

| Lane | Work | Suggested owner |
|---|---|---|
| 2a Apartment | crooked walls, rain window, bed, floorboards, lamps, shelf, rug, calendar, poster | Codex |
| 2b Gym corner | bench, dumbbells, mirror in the same handmade world | Codex / Claude |
| 2c Props | jars, iron pebbles (rigid bodies), bucket, tweezers, alarm clock | second Claude |
| 2d Phone | real Element 26 UI from the ShowcaseE26 repo (Record Book), screen emission | second Claude |

## Phase 3+ — animatic, shots, sound, delivery

To be broken into lanes after the room lighting approval.
