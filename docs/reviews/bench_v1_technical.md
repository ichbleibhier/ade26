# Benchmark v1 bedside corner: independent technical review (renders only)

Reviewed: renders/set/benchmark/v1/ (cine, cine_neutral, 5 neutral/graded pairs and macros) against docs/reference/miniature_refs/ (ref_miniature_study.jpg, ref_bed_scene.jpg). Judged from images only.

Overall: the cine frame reads as a competent, clean CG still life. It does not read as a handcrafted physical miniature. The references are dense, uneven, grimy, and overloaded with small made things; this set is tidy, uniform, and mostly made of smooth primitives with a texture on top.

## 1. Geometry and construction: NOT YET (mug, jar, books, bed: far off)

**Table (cine, macro_table, macro_books).** Best asset. Tapered top with rounded overhang, drawer with knob, lower shelf, slightly splayed legs. Problems:
- The top reads as one slab with a soft pillowed edge, not boards. No visible joints, no end grain, no nails or pegs (one pinprick dot in macro_table). No drawer gap/shadow line depth, no leg-to-apron joinery, no chips with exposed wood.
- The rounded bevel is uniformly soft, like clay; real hand-cut wood has crisp arrises with local wear.
- Legs and aprons are clean extrusions with no asymmetry beyond a slight lean.
- macro_books: shelf edge shows striped grain but it is a texture projected on the end face; no actual board thickness variation.

**Mug (macro_mug).** Far off. Body is a soft cylinder with a wavy rim, which is good in intent, but the handle is the problem: it is built from three sausage/capsule blobs that visibly do not blend into the body (top lug floats as a separate bead, joint is a visible pinch, bottom lug is a separate blob). Reads as hot dogs glued on. Rim has no thickness or visible interior wall; you cannot tell it is hollow. The unglazed pink foot is a flat band with a straight-ish cut line and looks like a different object, not a bare-clay foot with a glaze line and a drip edge.

**Jar (macro_jar, cine).** Perfect cylinder, uniform wall, flat machined base ring. Not irregular. Has a faint wavy distortion on the lower band (looks like a mesh artifact, not hand-blown character). No lid, no neck/shoulder detail, no seam, no bubbles. Wall thickness is readable only at the base.

**Iron pebbles (macro_jar, cine).** Two or three small grey blocky shards at the bottom, mostly hidden by a bright reflection and blur. Too few and too small to read as a pile; faceted but not clearly oxidised. They do not read in cine at all.

**Alarm clock (macro_clock).** Good silhouette: twin bells, hammer, feet, chrome bezel, pale blue body. Bezel and body are smooth, no weld, seam, screw, or back detail visible. Clock hands and numerals are too blurred to judge.

**Lamp (cine, macro_shade).** Pleated shade is a clean extruded corrugation: perfectly regular pleats, a mechanically even rim, a seam-less sheet. Real paper shades show uneven fold spacing, rim binding, wire spider, glue lap. The ceramic base is a smooth pear primitive; fine, but no cord visible on the table and no bulb or hardware.

**Books (cine, macro_books).** Better than expected: cover overhang, page block recess, rounded spine. But all three are the same rectangular slab with identical corner radius, no bevelled boards, no lifted cover, no bookmark, no title, no spine detail (spine faces away or is plain). The floor books at the lower right are cropped and heavily blurred.

**Wall (macro_wall, cine).** Wallpaper panels have a visible seam with an air gap and a curl showing white paper core, which is the strongest construction cue in the set. But the peeled-away area at the right (cine) has a stair-stepped, pixel-like torn edge, i.e. a low-res alpha mask, not a torn paper edge with thickness and lift. The exposed plaster underneath is a flat orange-brown texture with no layered build up, and the wall has no curvature or cupping. Baseboard is a simple strip with fine vertical striations, ending abruptly.

**Floor (macro_floor, cine).** Boards have gaps and nail heads, which is correct in kind. Weakness: board widths and heights are nearly identical, nail heads are round dots and too evenly placed, no splinters, no cupping, no board-end butt joints visible.

**Bed (cine).** Mattress is a flat orange block with sharp cuboid edges and a flat top, bedding has no fold or drape, pillow is a lumpy white pillow that does not touch the mattress convincingly. Bed rails/posts are thin tubes with a brass finial; the foot rail runs through the mattress edge at the lower left (visible rod emerging at the mattress side). Not a made object at all; this is the weakest asset.

**Intersections / floating:**
- A thin cord/rail runs diagonally behind the table and appears to end on the floor at the table leg (cine at ~x1000-1200, y520-910): unclear what it is. Not clearly a power cord (no plug, no lamp connection visible).
- Paper/note under the mug has a notched profile that reads as a cut-out, with the mug base blending into it with no visible contact shadow (macro_mug).
- Lamp base and mug touch the table with soft shadow only; nothing sits with a real contact line except the books.

## 2. Material realism, requirement by requirement

| Requirement | Verdict | Evidence |
|---|---|---|
| Wood: grain, joints, nails, chips, varying boards | Partly met | Grain is a visible streaked texture on the table top edge (macro_table graded) and shelf (macro_books). Painted surface wear is believable on the legs (cine). Joints, nail heads, chips mostly absent; floor boards vary in tone but not in thickness. |
| Walls: layered plaster, aged printed paper, peeling, seams, curvature | Partly met | Print and seam are good (macro_wall). Peeling edge is pixelated (cine). Plaster is a single flat tone, not layered. No curvature. |
| Fabric: woven fibres, frayed edges, drape | Not met | Mattress and pillow have a grainy tone only; no weave, no fraying, no drape. Cine shows a flat bed block. |
| Books: modelled covers, page blocks, worn corners | Partly met | Page blocks are clear (macro_books). Covers are smooth and plain, corner wear is faint, no cloth texture. |
| Paper: thickness, curls, handwriting | Not met | Only a beige sheet under the mug with notched outline. No curl, no thickness visible, no handwriting at all in any image. |
| Mug: hand-sculpted, asymmetric, glaze variation | Partly met | Rim is wavy, glaze has speckle, craquelure, and a pink bare foot (macro_mug). But handle looks like sausages and the speckle/craquelure is tiny and uniform. Glaze variation is slight. |
| Glass: thickness, irregular shape, readable in light | Partly met | Jar is readable in cine because of dark background and bright window reflection. It is too regular and clean; no bubbles, no thickness variation, no caustic or dust. |
| Iron pebbles: irregular, oxidised | Not met | Not legible in any image; a few grey blocks at bottom of jar. No pebbles on the table. No rust colour visible. |
| Metal: welds, screws, worn paint, tarnish | Not met | Bed rails are smooth black tubes with no welds or paint wear; chrome clock bezel is clean; brass knob and finial are clean. Floor nails are the only fastener detail. |

Material aesthetics note: surface finish is uniformly "soft satin" across nearly every asset (table, mug, books, clock body). Real miniatures vary between matte paper, chalky paint, shiny varnish and dust; here it all responds to light the same way, which is the clearest CG tell.

## 3. Lighting and cinematography: NOT YET

**Cine.** Exposure is low and flat in the left half; the bed, wall behind it and floor are muddy brown. The cold window / warm tungsten split is only weakly legible: a warm glow inside the shade and a cool glint on the jar, but no obvious cool key falling across the table and no warm pool on the wall or mattress from the lamp. The wallpaper on the right is lit evenly with no gradient, so it does not read as window light raking across it. Contact shadows under the table legs are very soft and light; the table floats slightly. Darkness is used to bury the left floor and the underside of the table (macro_floor is almost black), which violates "never use darkness to hide modelling". Depth of field is mild in cine and acceptable; the lamp shade top is cut off by the frame, which is a poor composition choice for the hero object, and the books at lower right are cropped awkwardly.

**cine vs cine_neutral.** The neutral pass is actually more readable (wall colour, bed, floor detail) and the graded version crushes shadows. The grade is doing harm to the modelling.

**Close-ups (does each show what it is for?):**
- macro_mug: focus is on the mug body but the handle and rim are the interesting parts; handle is slightly soft. It does show glaze and foot, but exposes the handle flaw. Hot spots on the right of the mug blow out. Passes as a close-up, fails as flattering.
- macro_table: focus plane is wrong. The sharp area is a thin band along the rim edge; the grain and any joinery are blurred. Does not show craftsmanship. Fails.
- macro_floor: nearly black, extremely blurred foreground and background, a single nail is sharp. Does not show floor craftsmanship. Fails.
- macro_wall: sharpest and most useful; shows print, seam, and paper edge. Too dark and low contrast, but passes.
- macro_books: focus is on nothing in particular; the page blocks are soft, the cover edges soft, the shelf end grain slightly sharper. Passes only as a mood shot, not as proof of worn corners.
- macro_clock: out of focus on the face; the dial, hands and numerals (the point of the shot) are blurred. Fails.
- macro_jar: focus lands on the foot of the jar and the pebbles are soft. Pebbles unreadable. Fails for its purpose.
- macro_shade: pleats and warm interior glow are the best lighting moment in the set, but the focus is on the rim only and the lower part is soft. Passes.

Depth of field overall is too shallow for a macro of this size and is hiding detail rather than sensorially selling scale. A real miniature at this scale (reference) is photographed with deep focus, ambient fill, and practicals that burn warm; ref_bed_scene has a bright, saturated, hand-painted lampshade, paper that crinkles, and a clear key/fill separation; none of that is here.

## 4. Gap against references

ref_miniature_study has varied floorboard widths with gaps, cut-ends, uneven wood tones, hand-lettered boxes, scattered paper, stained surfaces and an obvious layer of dust. ref_bed_scene has crinkled foil, hand-painted fabric prints, saturated warm light, lumpy hand-modelled forms. The benchmark has none of the clutter-as-storytelling and none of the lumpiness; its richness is in speckle and noise, not in modelled variation.

## 5. Top 10 fixes, ranked

1. **Rebuild the mug handle as a single continuous, tapered loop that blends into the body** (thicker at the join, flattened section, thumb dent) and give the rim real wall thickness and visible interior. Currently the single most visible modelling failure.
2. **Rebuild the bed**: tucked blanket with real folds and drape, mattress with rounded edges and piping, pillow resting with weight; fix the rod that pokes through the mattress side. Add a woven/fibre normal map and frayed hem on the blanket.
3. **Fix the macro focus and framing**: use deeper focus (f/8-f/16 equivalent) and place the focus plane on the subject for table, clock, jar, floor, and books; keep rack focus to the cine only. Each macro must show its requirement: grain/joint, dial/hands, pebbles, nail/board, corner wear.
4. **Lighting pass**: make the window a clear cold key with a visible falloff across the wall and table top, and a warm tungsten pool from the lamp on the table and wall. Raise exposure in the shadows (lift, do not crush); remove the darkening grade in the left of cine and the floor macro.
5. **Add contact shadows / ambient occlusion and tiny gaps**: under table legs, mug, clock, lamp, jar, books. Objects currently sit softly.
6. **Wood construction**: split the table top into 2-3 boards with visible seams and end grain, add nail/peg heads, chips revealing bare wood, drawer gap with depth; vary the floorboard thickness, width, cupping, and end joints.
7. **Jar and iron pebbles**: make the jar irregular (slightly tapered, thicker base, bubbles, seam, a wobble in the rim) and fill it with a visible handful of 10-20 jagged, rust-coloured fragments, and put a few on the table. Currently they do not read.
8. **Paper**: model sheets with real thickness, a curl or dog-ear, and legible handwriting (a texture of ink lines is enough). Add torn plaster layers where the wallpaper is peeled and replace the stair-stepped alpha edge with a true torn mesh edge or a high-res mask with fibre edge.
9. **Metal detail**: weld blobs and paint chips at the bed rail joints, screw heads and a back plate on the clock, tarnish on the brass knob, rust specks on the bed. Currently clean.
10. **Break the uniform finish**: assign distinct roughness per material (chalky paint, waxed varnish, bare paper, dull cloth), add dust and fingerprints, and add asymmetry to the lamp shade pleats (uneven spacing, glue lap, rim binding) and the books (different sizes, one lifted cover, titles).
