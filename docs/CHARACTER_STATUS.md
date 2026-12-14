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
| 7 | 16 | 7 | `review_r7.md` (latest; read in full) |

Counts are row verdicts from the judge, not a similarity score.

## State after round 7 (2026-12-14)

Latest review sheets: `renders/arthur/review_r7/01-22_*.png` (committed). Geometry is
judged on untextured clay; materials have not been judged in this loop.

**Approved by the judge:** skull, forehead, face length, jaw and chin, eye size and
placement, pupils and gaze, upper lids, lower lids and bags, brows, nose front and
profile, ear shape and placement, hair front silhouette, hair strand character, neck;
overall proportions, torso and sweater hem, sleeves and cuffs, suspenders, shorts,
legs, socks.

**Still rejected (exact changes in `review_r7.md`, top 5 first):**

1. Lower face: a groove from each nose wing round the mouth makes a snout; lips ~1/4
   eye ahead of the chin in profile; lower lip still a shelf in 3/4; pinched mouth
   corners; drip bead at the end of the philtrum; a knob under the chin.
2. Posed-figure skinning (rig rest pose, sheets 19-22): the front collar does not follow
   the head tilt (pokes through the chin, neck shows); skin through the socks; hands cut
   into the legs.
3. Front collar: almost no roll at the front (the back roll is right).
4. Shoulders and arms overcorrected to narrow: deltoids up and out ~20 px each side
   (slope 20-25 degrees), elbows and cuffs out ~25 px, hands unchanged.
5. Hands: one stray finger points backward; ball fingertips in back view; hands ~1/4
   too narrow; thumb ~1/3 too short. Rest pose: feet out 10 degrees, belly back ~1/3
   eye, hands in front of the thighs. Crown scalp patches; 1-2 more lace crossings.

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

* Not approved by the owner; the judge still rejects 13 rows.
* `build_arthur.py` builds its own procedural suspender straps from `landmarks.json`;
  the sculpted `suspenders.ply` is used by the review tools and the rig. Pick one before
  the final .blend (the sculpted one is what the judge approved).
* `build_arthur.py` face cameras use `HEAD_OFFSET` only, not the head scale and lift
  (`arthur_dims.head_to_world`). Fix before rendering face sheets with it.
* Hair has a few loose crumb pieces after cleanup (defects.md); not visible in sheets.
* The render PC once hard-froze on a Cycles adaptive-subdivision macro render.
  Adaptive subdivision is opt-in; review renders are Workbench only.
