# Arthur — character status

**Approval: NOT YET APPROVED.** Owner approval is required before any set, animation or
shot work starts. Record it here: date, what was approved, by whom.

## History

| Date | Version | Result |
|---|---|---|
| 2026-12-13 | v1 (first pass) | **Rejected** by owner: too smooth/round/symmetric, cartoon-frightened face, small hands, wire hair on a bald scalp, tube-striped sweater, generic studio light. Renders kept in `renders/arthur/v1_rejected/`. |
| 2026-12-13 | v2 (reconstruction) | In review — see below. |
| 2026-12-13 | v2 full-res baseline | All parts re-sculpted at full resolution on the RTX 3060 PC with the unchanged v2 script (committed meshes had been a mix of preview and full). Not yet rendered. |

## v2 checklist against the owner's reconstruction brief

| Item | State | Notes |
|---|---|---|
| Reference analysis + overlays | done | `docs/ARTHUR_REFERENCE_ANALYSIS.md`, `tools/review/compare.py`; per-view crops via `tools/review/ref_crops.py` |
| Full-resolution meshes | done | baseline from the unchanged v2 script; head, body, sweater, shorts and socks had been preview-resolution |
| Silhouette / proportions | iterating | front overlay matches landmark heights; side depth still being tuned |
| Head, eyes, lids, nose, ears, mouth, brows | iterating | rebuilt from scratch |
| Hands | iterating | pressed grooves between fingers added to the sculpt — **not yet sculpted/rendered** |
| Hair | iterating | thinner (2.9–4.3 mm vs 4.2–6.6 mm radius), more splayed, 112 strands — **not yet sculpted/rendered** |
| Clothing | iterating | lumpier knit with grime blotches; darker, chunkier boots — **written, not yet rendered** |
| Eyelids / nose | iterating | heavier, thicker lids on every expression; terracotta nose — **written, not yet rendered** |
| Layered clay materials | iterating | `docs/LOOKDEV.md` |
| Technical + cinematic lighting | done (stand-in) | cinematic rig is a stand-in until the apartment set exists |
| Expression library (9) | pending | replacement faces via `--expression` |
| Rig | rewritten, **never run** | `rig_arthur.py` + `build_arthur.py --rig`: sculpt-driven finger bones, capsule weights, IK with solved poles, curl drivers, face swap, self-test |
| Cinematic tests (bed, apartment, pebble, curl) | written, **never run** | `tools/blender/poses.py` (`--pose`), stand-in blocking props only |
| Editable .blend | pending | `assets/blender/arthur_character.blend` |

## Known limitations (kept honest)

* No render of v2 exists on this branch yet: every fix above is code only until it has
  been rendered and compared side by side with the reference.
* The render PC hard-froze during an adaptive-subdivision macro render (5 levels, 1 px
  dicing). Adaptive subdivision is now opt-in and capped; see `docs/HANDOFF.md`.
* The committed meshes are the full-res **baseline** (pre-fix script). The sculpt script
  on this branch is ahead of them: re-sculpt `head,hair,body_skin,boots` before judging
  the fixes.
