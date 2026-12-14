"""Download the CC0 assets the apartment set uses (Poly Haven, public API, no login).

  python tools/set/fetch_assets.py            # everything below, skips files already present
  python tools/set/fetch_assets.py --list     # just print what would be fetched

Files go to assets/external/polyhaven/<asset_id>/ (git-ignored; this script is the record).
Licences are written to assets/external/LICENSES.md. Every Poly Haven asset is CC0.
Owner approval for these downloads: chat, 2026-12-13 ("you may use free models online and
textures", "i accept everything"). Scope: CC0 only, no .blend files, <= 50 MB per file.

Textures are used for structure only (grain, cracks, weave, wear masks) and are tinted and
scaled to miniature scale in tools/blender/set_materials.py; see docs/SET_APARTMENT.md.
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "external", "polyhaven")
API = "https://api.polyhaven.com/files/"
UA = {"User-Agent": "e26-set-fetch/1.0"}
MAX_BYTES = 50 * 1024 * 1024

# texture id -> (resolution, maps, what it is for)
TEXTURES = {
    "wood_floor_worn": ("2k", ["Diffuse", "nor_gl", "Rough", "Displacement"], "floorboards: grain + wear structure"),
    "fine_grained_wood": ("2k", ["Diffuse", "nor_gl", "Rough"], "hand-cut furniture wood grain (desk, shelves, chair)"),
    "old_planks_02": ("2k", ["Diffuse", "nor_gl", "Rough"], "collection shelf boards, crates, beams"),
    "decrepit_wallpaper": ("2k", ["Diffuse", "nor_gl", "Rough"], "lower-wall printed wallpaper: wear, stains, seams"),
    "worn_cracked_plaster": ("2k", ["Diffuse", "nor_gl", "Rough", "Displacement"], "upper wall / ceiling painted plaster"),
    "damaged_plaster": ("2k", ["Diffuse", "nor_gl", "Rough"], "water stain / damage masks"),
    "knitted_fleece": ("1k", ["Diffuse", "nor_gl", "Rough"], "bed blanket knit"),
    "rough_linen": ("1k", ["Diffuse", "nor_gl", "Rough"], "sheet, pillows, curtains, lamp shade weave"),
    "dirty_carpet": ("1k", ["Diffuse", "nor_gl", "Rough"], "rug fibre and dirt"),
    "rusty_painted_metal": ("1k", ["Diffuse", "nor_gl", "Rough", "Metal"], "painted iron bed frame, tin wear"),
    "rusty_metal_02": ("1k", ["Diffuse", "nor_gl", "Rough"], "cast iron dumbbells, bucket"),
    "brown_leather": ("1k", ["Diffuse", "nor_gl", "Rough"], "aged leather (exercise mat, strap)"),
}

# model id -> what it is for (glTF 1k)
MODELS = {
    "alarm_clock_01": "battered alarm clock (shot 01)",
    "desk_lamp_arm_01": "gooseneck desk lamp",
    "WoodenChair_01": "spindle/wooden chair",
    "old_bed_frame": "iron bed frame",
    "lightbulb_01": "bare bulb",
    "pull_chain_light_socket": "bulb holder",
    "potted_plant_02": "struggling houseplant (leaves trimmed/browned in the set script)",
    "vintage_wooden_drawer_01": "chest of drawers",
    "wooden_crate_01": "foreground crate",
    "hanging_picture_frame_01": "old photograph frame",
    "decorative_book_set_01": "books",
    "metal_jug": "tin jug / prop",
}


def get_json(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def download(url, dest, size=None):
    if os.path.exists(dest) and (size is None or os.path.getsize(dest) == size):
        return "skip"
    if size and size > MAX_BYTES:
        return f"TOO BIG ({size / 1e6:.0f} MB), skipped"
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=300) as r, open(tmp, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    os.replace(tmp, dest)
    return "ok"


def fetch_texture(tid, res, maps):
    files = get_json(API + tid)
    for m in maps:
        if m not in files:
            print(f"  {tid}: no map {m}")
            continue
        r = files[m].get(res) or files[m].get("1k")
        e = r.get("jpg") or r.get("png")
        name = f"{tid}_{m.lower()}.{('jpg' if 'jpg' in r else 'png')}"
        print(f"  {tid}/{name}: {download(e['url'], os.path.join(OUT, tid, name), e.get('size'))}")


def fetch_model(mid):
    files = get_json(API + mid)
    g = files["gltf"].get("1k") or files["gltf"][sorted(files["gltf"])[0]]
    g = g["gltf"]
    d = os.path.join(OUT, mid)
    print(f"  {mid}/{mid}.gltf: {download(g['url'], os.path.join(d, mid + '.gltf'), g.get('size'))}")
    for rel, e in g.get("include", {}).items():
        download(e["url"], os.path.join(d, *rel.split("/")), e.get("size"))


def write_licenses():
    p = os.path.join(ROOT, "assets", "external", "LICENSES.md")
    lines = ["# External assets (all CC0 1.0, Poly Haven)", "",
             "Downloaded by `tools/set/fetch_assets.py` (the files themselves are git-ignored).",
             "Licence: CC0 1.0 Universal, https://polyhaven.com/license. No attribution required;",
             "credited anyway.", "", "| Asset | Type | Source | Used for |", "|---|---|---|---|"]
    for k, (_, _, use) in TEXTURES.items():
        lines.append(f"| {k} | texture | https://polyhaven.com/a/{k} | {use} |")
    for k, use in MODELS.items():
        lines.append(f"| {k} | model (glTF 1k) | https://polyhaven.com/a/{k} | {use} |")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def main():
    if "--list" in sys.argv:
        print("\n".join(list(TEXTURES) + list(MODELS)))
        return
    for tid, (res, maps, _) in TEXTURES.items():
        try:
            fetch_texture(tid, res, maps)
        except Exception as e:  # keep going: the set has procedural fallbacks
            print(f"  {tid}: FAILED {e}")
    for mid in MODELS:
        try:
            fetch_model(mid)
        except Exception as e:
            print(f"  {mid}: FAILED {e}")
    write_licenses()


if __name__ == "__main__":
    main()
