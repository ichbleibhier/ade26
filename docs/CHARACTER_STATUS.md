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
| Hands | iterating | rebuilt, nails + joint creases; finger separation still to improve |
| Hair | iterating | hand-rolled strands fused into patchy matted roots |
| Clothing | iterating | knit, strap compression grooves, seams, rolled cuffs/socks, laced boots |
| Layered clay materials | iterating | `docs/LOOKDEV.md` |
| Technical + cinematic lighting | done (stand-in) | cinematic rig is a stand-in until the apartment set exists |
| Expression library (9) | pending | replacement faces via `--expression` |
| Rig | drafted, untested | `tools/blender/rig_arthur.py` |
| Cinematic tests (bed, apartment, pebble, curl) | pending | need rig + minimal set |
| Editable .blend | pending | `assets/blender/arthur_character.blend` |

## Known limitations (kept honest)

_Filled in after each review pass._
