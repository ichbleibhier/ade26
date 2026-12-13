# Element 26 — "A Very Small Thing" (clay stop-motion ad)

A 50-second advertisement for the **Element 26** workout app
([ShowcaseE26](https://github.com/ichbleibhier/ShowcaseE26)), made entirely in Blender as a
photoreal simulation of a hand-sculpted plasticine stop-motion film.

> Arthur wants to be stronger. After every workout a tiny iron pebble falls from his
> phone. The jars quietly multiply until the shelf collapses — and he finds he can lift
> the whole bucket. *Little things become big things. Every rep adds up.*

The full creative treatment is in [`docs/reference/Element_26_Creative_Treatment.pdf`](docs/reference/Element_26_Creative_Treatment.pdf),
summarized in [`docs/CREATIVE_BRIEF.md`](docs/CREATIVE_BRIEF.md).

## Status

| Phase | State |
|---|---|
| 1. Arthur character (sculpt, materials, expressions, rig) | **in progress — awaiting owner approval** |
| 2. Apartment + gym sets | not started (blocked on phase 1 approval) |
| 3. Animatic (timed, 50 s) | not started |
| 4. Shots, simulation, lighting, render | not started |
| 5. Sound, edit, 9:16 + 16:9 delivery | not started |

Nothing past phase 1 starts until the owner explicitly approves the character.
Live status: [`docs/CHARACTER_STATUS.md`](docs/CHARACTER_STATUS.md). Agents: read [`AGENTS.md`](AGENTS.md) first;
a new lead agent starts with [`docs/HANDOFF.md`](docs/HANDOFF.md).

## Repository layout

```
docs/                     brief, reference analysis, look-dev notes, status, plans
  reference/              treatment PDF + extracted concept frames (authoritative design)
tools/
  sculpt/sdf.py           numpy signed-distance-field toolkit
  sculpt/arthur_sculpt.py sculpts Arthur's clay parts -> assets/meshes/arthur/*.ply
  blender/clay_materials.py  layered procedural plasticine shaders
  blender/build_arthur.py    assembles Arthur, lighting rigs, cameras, renders sheets
  review/compare.py       reference vs render side-by-side + overlay
  review/make_sheets.py   builds the turnaround / face / material / expression sheets
assets/
  meshes/arthur/          generated clay meshes (+ expr_<name>/ replacement faces)
  blender/                saved .blend files
renders/arthur/           review renders; v1_rejected/ keeps the rejected first model
```

## Requirements

* Blender **5.3.1** (Cycles; NVIDIA OptiX used when present). The scripts run headless.
  Read the render-safety rules in `docs/HANDOFF.md` before rendering.
* Python 3.12 with `numpy`, `scikit-image`, `pillow` (`pip install -r requirements.txt`).

## Rebuild Arthur from scratch

```bash
# 1. sculpt the clay parts (about 11 min at full resolution on the RTX 3060 PC; --res-scale 2.5 for a quick preview)
python tools/sculpt/arthur_sculpt.py
# replacement faces for the expression library
python tools/sculpt/arthur_sculpt.py --expression determined --parts head,hair

# 2. assemble, light and render (BLENDER = path to blender.exe)
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --render turnaround --save
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --render face,material
"$BLENDER" -b --factory-startup -P tools/blender/build_arthur.py -- --light cinematic --render face_threeq

# 3. compare with the approved reference
python tools/review/compare.py REF.png renders/arthur/v2/turn_front.png out.png --guides
```

`build_arthur.py --help`-style options are documented at the top of the script.

## Scale and conventions

* 1 Blender unit ≈ 25 cm of real puppet; Arthur is 1.0 BU tall (boot sole to hair tips).
* +Z up, Arthur faces −Y, his right side is −X. 24 fps, animated mostly on twos.
* Depth of field: Blender f-stop = real-world f-stop ÷ 4 (scene is 4× the real puppet).
