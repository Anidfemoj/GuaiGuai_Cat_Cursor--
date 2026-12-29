import sys
import tempfile
from pathlib import Path

from catcursor import __version__
from catcursor.art import app_icon

ROOT = Path(__file__).resolve().parent


def write_version(path):
    from PyInstaller.utils.win32 import versioninfo as v
    number = tuple(int(n) for n in __version__.split(".")) + (0,)
    strings = {"FileDescription": "Cat Cursor 猫咪鼠标", "ProductName": "Cat Cursor",
               "FileVersion": __version__, "ProductVersion": __version__,
               "OriginalFilename": "CatCursor.exe", "InternalName": "CatCursor"}
    values = [v.StringStruct(key, val) for key, val in strings.items()]
    table = v.StringFileInfo([v.StringTable("080404B0", values)])
    language = v.VarFileInfo([v.VarStruct("Translation", [2052, 1200])])
    fixed = v.FixedFileInfo(filevers=number, prodvers=number, fileType=1, OS=0x40004)
    info = v.VSVersionInfo(ffi=fixed, kids=[table, language])
    path.write_text(str(info), encoding="utf-8")


def build():
    if sys.platform != "win32":
        raise SystemExit("请在 Windows 上运行 build.py。")
    try:
        import PyInstaller.__main__ as packager
    except ImportError as exc:
        raise SystemExit("请先运行 python -m pip install -r requirements-build.txt") from exc
    icon = ROOT / "assets" / "cat.ico"
    icon.parent.mkdir(parents=True, exist_ok=True)
    icon.write_bytes(app_icon())
    with tempfile.TemporaryDirectory(prefix="catcursor-build-") as directory:
        version = Path(directory) / "version.txt"
        write_version(version)
        packager.run([
            "--onefile", "--windowed", "--noupx", "--noconfirm",
            "--name", "CatCursor", "--icon", str(icon),
            "--version-file", str(version),
            "--add-data", str(icon) + ";assets",
            "--add-data", str(ROOT / "licenses") + ";licenses",
            "--distpath", str(ROOT),
            "--workpath", str(Path(directory) / "work"),
            "--specpath", directory,
            str(ROOT / "main.py"),
        ])


if __name__ == "__main__":
    build()
