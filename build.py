"""Zips worlds/botw into botwsw.apworld (the package inside is botwsw, as Archipelago wants it named like the file).
The same sources make the same file, byte for byte.

    python build.py [install folder, e.g. C:/ProgramData/Archipelago/custom_worlds]
"""
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORLD = HERE / "worlds" / "botw"
CONTAINER = {"version": 7, "compatible_version": 7}  # (the apworld format's: Archipelago docs/apworld specification.md)
TEXT = {".py", ".json", ".md"}
LEFT_OUT = {"__pycache__", "test"}


def version():
    """the mod's version: everything (launcher, tools, PopTracker pack) reads it here"""
    return json.loads((WORLD / "archipelago.json").read_text(encoding="utf8"))["world_version"]


def build(folder=HERE):
    out = Path(folder) / "botwsw.apworld"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(WORLD.rglob("*")):
            rel = p.relative_to(WORLD)
            if not p.is_file() or LEFT_OUT & set(rel.parts):
                continue
            data = p.read_bytes()
            if rel.as_posix() == "archipelago.json":
                data = json.dumps(json.loads(data) | CONTAINER, indent=4).encode()
            elif p.suffix in TEXT:
                data = data.replace(b"\r\n", b"\n")
            z.writestr(zipfile.ZipInfo(f"botwsw/{rel.as_posix()}", (1980, 1, 1, 0, 0, 0)), data, zipfile.ZIP_DEFLATED, 9)
    return out


if __name__ == "__main__":
    print(build(sys.argv[1] if len(sys.argv) > 1 else HERE))
