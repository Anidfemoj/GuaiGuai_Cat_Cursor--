"""Export the exact desktop pets as iOS sprite atlases (standard library only)."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from catcursor import __version__, art
from catcursor.drawing import Raster

STATES = ("sit", "run", "blink", "swipe", "grab", "curl", "loaf", "sleep", "drool")
CELL_W, CELL_H, COLUMNS = 128, 115, 12


def export(destination=None):
    folder = Path(destination) if destination else ROOT/"ios"/"GuaiGuaiPets"/"Pets"
    folder.mkdir(parents=True, exist_ok=True)
    pets = []
    for skin, coat in enumerate(art.COATS):
        stride = COLUMNS*CELL_W*4
        pixels = bytearray(stride*len(STATES)*CELL_H)
        for row, state in enumerate(STATES):
            for phase in range(COLUMNS):
                image = art.cat(skin, state, phase, False, CELL_W)
                for y in range(CELL_H):
                    offset = (row*CELL_H+y)*stride+phase*CELL_W*4
                    pixels[offset:offset+CELL_W*4] = image.data[y*CELL_W*4:(y+1)*CELL_W*4]
        from catcursor.drawing import Image
        filename = "pet_%02d.png" % skin
        (folder/filename).write_bytes(Image(COLUMNS*CELL_W, len(STATES)*CELL_H, bytes(pixels)).png())
        pets.append({"id": skin, "name": coat.title, "kind": coat.kind, "atlas": filename})
        print("Exported pet %d/24" % (skin+1), flush=True)
    manifest = {"version": __version__, "columns": COLUMNS, "cell_width": CELL_W,
                "cell_height": CELL_H, "states": list(STATES), "pets": pets}
    (folder/"manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    if destination is None:
        icon_folder = ROOT/"ios"/"GuaiGuaiPets"/"Assets.xcassets"/"AppIcon.appiconset"
        icon_folder.mkdir(parents=True, exist_ok=True)
        # The app icon has an opaque pink background, as required for iOS icons.
        icon = Raster(256, 256, "fff0f7")
        pet = art.portrait(0, 236)
        for y in range(pet.h):
            for x in range(pet.w):
                index = (y*pet.w+x)*4
                icon.blend(10+x, 10+y, tuple(pet.data[index:index+4]))
        (icon_folder/"AppIcon.png").write_bytes(icon.image().smooth_scaled(1024, 1024).png())


if __name__ == "__main__":
    export(sys.argv[1] if len(sys.argv) > 1 else None)
