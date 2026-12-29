import json
import plistlib
import struct
import unittest
import zlib
from pathlib import Path
from xml.etree import ElementTree

from catcursor import __version__, art

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "ios" / "GuaiGuaiPets"


def read_exported_png(path):
    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Invalid PNG signature")
    position, compressed, dimensions = 8, bytearray(), None
    while position < len(data):
        length = struct.unpack_from(">I", data, position)[0]
        tag = data[position+4:position+8]
        payload = data[position+8:position+8+length]
        crc = struct.unpack_from(">I", data, position+8+length)[0]
        if zlib.crc32(tag+payload) != crc:
            raise ValueError("Invalid PNG checksum")
        if tag == b"IHDR":
            width, height, depth, color, compression, filtering, interlace = struct.unpack(">2I5B", payload)
            if (depth, color, compression, filtering, interlace) != (8, 6, 0, 0, 0):
                raise ValueError("Unsupported exported PNG format")
            dimensions = width, height
        elif tag == b"IDAT":
            compressed.extend(payload)
        position += length+12
    width, height = dimensions
    raw = zlib.decompress(compressed)
    stride = width*4+1
    if len(raw) != stride*height or any(raw[y*stride] != 0 for y in range(height)):
        raise ValueError("Incomplete exported PNG")
    return width, height, b"".join(raw[y*stride+1:(y+1)*stride] for y in range(height))


class IOSResourceTests(unittest.TestCase):
    def test_catalog_and_atlases_match_desktop_art(self):
        catalog = json.loads((APP/"Pets"/"manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(catalog["version"], __version__)
        self.assertEqual(catalog["states"], ["sit", "run", "blink", "swipe", "grab", "curl", "loaf", "sleep", "drool"])
        self.assertEqual(catalog["columns"], 12)
        self.assertEqual(len(catalog["pets"]), len(art.COATS))
        cell_w, cell_h = catalog["cell_width"], catalog["cell_height"]
        for index, (pet, coat) in enumerate(zip(catalog["pets"], art.COATS)):
            with self.subTest(pet=index):
                self.assertEqual((pet["id"], pet["name"], pet["kind"]), (index, coat.title, coat.kind))
                self.assertEqual(pet["atlas"], "pet_%02d.png" % index)
                width, height, pixels = read_exported_png(APP/"Pets"/pet["atlas"])
                self.assertEqual((width, height), (cell_w*12, cell_h*9))
                if index in (0, 18, 19):
                    for state in ("sit", "loaf", "drool"):
                        row, column = catalog["states"].index(state), 5
                        cropped = b"".join(pixels[((row*cell_h+y)*width+column*cell_w)*4:
                                                  ((row*cell_h+y)*width+(column+1)*cell_w)*4]
                                           for y in range(cell_h))
                        self.assertEqual(cropped, art.cat(index, state, column, False, cell_w).data)

    def test_ios_bundle_configuration_and_icon(self):
        with (APP/"Info.plist").open("rb") as stream:
            info = plistlib.load(stream)
        self.assertEqual(info["CFBundlePackageType"], "APPL")
        self.assertIn("UIApplicationSceneManifest", info)
        scheme = ElementTree.parse(ROOT/"ios"/"GuaiGuaiPets.xcodeproj"/"xcshareddata"/"xcschemes"/"GuaiGuaiPets.xcscheme")
        self.assertEqual(scheme.find(".//BuildableReference").get("BlueprintName"), "GuaiGuaiPets")
        width, height, pixels = read_exported_png(APP/"Assets.xcassets"/"AppIcon.appiconset"/"AppIcon.png")
        self.assertEqual((width, height), (1024, 1024))
        self.assertEqual(set(pixels[3::4]), {255})


if __name__ == "__main__":
    unittest.main()
