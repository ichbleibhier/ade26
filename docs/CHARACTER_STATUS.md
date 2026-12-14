# Arthur — character status

**Approval: NOT YET APPROVED.** Owner approval is required before any set, animation or
shot work starts. Record it here: date, what was approved, by whom.

## History

| Date | Version | Result |
|---|---|---|
| 2026-12-13 | v1 (first pass) | **Rejected** by owner: too smooth/round/symmetric, cartoon-frightened face, small hands, wire hair on a bald scalp, tube-striped sweater, generic studio light. Renders kept in `renders/arthur/v1_rejected/`. |
| 2026-12-13 | v2 (reconstruction) | Owner rejected iteration 1 (geometry before materials; head and hair reconstruction directives). |
| 2026-12-13/14 | v2, review rounds 1-7 | Iterated with an independent Opus judge over 36 rows (22 head, 14 body). See below and `docs/REVIEW_LOOP.md`. |

## Judge verdicts per round (independent reviewer, images only)

| Round | Head approved (of 22) | Body approved (of 14) | Report |
|---|---|---|---|
| 1 | head only, mostly rejected | — | `docs/reviews/head_review_r1.md` |
| 2 | 3 of 36 in total | | `review_r2.md` |
| 3 | 8 | 0 | `review_r3.md` |
| 4 | 12 | 4 | `review_r4.md` |
| 5 | 15 | 5 | `review_r5.md` |
| 6 | 13 (bags reopened) | 5 | `review_r6.md` |
| 7 | 16 | 7 | `review_r7.md` |
| 8 | 17 | 13 | `review_r8.md` (latest; read in full) |

Counts are row verdicts from the judge, not a similarity score.

## State after round 8 (2026-12-14)

Latest review sheets: `renders/arthur/review_r8/01-22_*.png` (committed). Geometry is
judged on untextured clay; materials have not been judged in this loop.

**Approved by the judge:** every body row except the posed stance (proportions,
shoulders, torso, collar, sleeves, suspenders, shorts, arms, hands, legs, socks, boots,
back view); 17 of 22 head rows (all but cheeks, mouth, hair side/back, construction
and overall identity, which follow from the first three).

**Still rejected (exact changes in `review_r8.md`):**

1. Rest pose (rig): hands ~60 px too high (use ~5 degrees shoulder flex, 0-5 elbow);
   belly ~15 px too far forward (~5 degrees less lumbar arch or a 3-5 degree pelvis tuck).
2. Skinning: neck/head mesh pokes through the sweater front when the neck bends; an
   elbow dot through the right sleeve in the back view.
3. Cheeks: a U-groove from the nose wings round the mouth still makes a muzzle block.
4. Mouth: the crease reads as a slot with raised edges and fine ridges; wants one
   arched incised line with a soft lower swell.
5. Hair: scalp shows through the crown and back; add a thin hair-coloured scalp layer.

## Deliverables checklist

| Item | State |
|---|---|
| Reference analysis, per-view crops, reference landmarks | done (`docs/reference/ref_landmarks.json`, `renders/arthur/refcrops/`) |
| Review tooling (head, body, defects, pose sheets) | done, `tools/review/` |
| Full-resolution meshes | head, hair, body_skin, sweater, suspenders, boots, socks full res (rounds 6/7); shorts unchanged since round 4 |
| Rig | builds and skins every part on the current meshes; "rest" pose added; skinning faults listed above; `test_rig` self-test **not yet run** |
| Expression library (9) | pending: the neutral face must pass first |
| Materials | `clay_materials.py` changes (terracotta nose, darker boots, lumpier grimy knit) written earlier, **not yet judged**; geometry first, per the owner |
| Comparison sheet, turnaround, face, material, expression sheets | pending |
| Cinematic tests (bed edge, standing, pebble, dumbbell) | pending (poses written, not tuned) |
| Packed editable .blend | pending |

## Known limitations (kept honest)

* Not approved by the owner; the judge still rejects 6 rows (round 8).
* `build_arthur.py` builds its own procedural suspender straps from `landmarks.json`;
  the sculpted `suspenders.ply` is used by the review tools and the rig. Pick one before
  the final .blend (the sculpted one is what the judge approved).
* `build_arthur.py` face cameras use `HEAD_OFFSET` only, not the head scale and lift
  (`arthur_dims.head_to_world`). Fix before rendering face sheets with it.
* Hair has a few loose crumb pieces after cleanup (defects.md); not visible in sheets.
* The render PC once hard-froze on a Cycles adaptive-subdivision macro render.
  Adaptive subdivision is opt-in; review renders are Workbench only.
