"""Makes dist/BotW-Archipelago-Launcher.exe: one file with the launcher, the tools that make the changed game files, the
world, and what differs between Savage Wind's program and the mod's. No game file goes in, and no savagewind.exe.

    python launcher/build_launcher.py "<a Savage Wind folder, as released>" "<the mod's savagewind.exe>"
    python launcher/build_launcher.py          (again, with the differences of the last time)

The second is built from the same source (README.md, Building savagewind.exe) and has no debug data left (strip). Two more
for each other build of that version the launcher should know, a fork's for example: its folder, and the mod built from it.
"""
import ast
import hashlib
import json
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from importlib.metadata import distribution
from pathlib import Path
from urllib.parse import unquote

import bsdiff4
import PyInstaller.__main__

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(HERE), str(ROOT)]
import build  # noqa: E402  (the apworld's)
import install  # noqa: E402

NAME = "BotW-Archipelago-Launcher"
WORK = ROOT / "build" / "launcher"
FILES = WORK / "files"  # what goes in, laid out as in the repository
TAKEN = ["tools/*.py", "tools/*.json", "tools/*.png", "worlds/botw/*.py", "worlds/botw/archipelago.json",
         "worlds/botw/data/*", "docs/fonts/*", "launcher/page.html", "launcher/payload/*", "botwsw.apworld"]
OURS = {"extract", "runes", "runes_koroks"}  # (the tools that only make the world's data)
PACKAGES = ["oead", "evfl", "pillow", "bsdiff4", "pywebview", "pythonnet", "clr_loader", "cffi", "pycparser", "bottle",
            "typing_extensions"]  # the Python packages in it
LEFT_OUT = ["tkinter", "PIL.AvifImagePlugin", "PIL._avif", "PIL.ImageTk", "PIL.ImageQt", "numpy", "setuptools",
            "pkg_resources", "webview.platforms.qt", "webview.platforms.gtk", "webview.platforms.cocoa",
            "webview.platforms.android", "webview.platforms.cef"]
ABOUT = """Breath of the Wild x Archipelago, launcher {version}
{site}

A fan project, not affiliated with or endorsed by Nintendo. It holds no game file, and not Savage Wind's program either:
only what the mod changes in it.

The launcher, its tools and the mod are under the MIT License, below. oead and evfl, which read and write the game's
files, are under the GNU General Public License, version 2 or later; so this program, which has them in it, can be passed
on as a whole under that license. The source of all of it:
  the launcher, its tools, the mod  {site}
  oead                              https://github.com/zeldamods/oead
  evfl                              https://github.com/zeldamods/evfl
  PyInstaller, which starts it      https://github.com/pyinstaller/pyinstaller (GPL 2 or later; its exception lets the
                                    programs it makes have any license)
Ask at the first address if one of them isn't there any more.

Looks: Zelda BOTW UI Kit by Hunter Paramore, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), adapted
(https://www.figma.com/community/file/965825767811358609), some of its drawings by way of zelda-hyrule-ui
(https://github.com/chaos-xxl/zelda-hyrule-ui). Hylia Serif by Omni Jacala, free, not to be sold
(https://artsyomni.com/hyliaserif). Archipelago's logo, on the Archipelago Item: (c) 2022 Krista Corkos and Christopher
Wilson, CC BY-NC 4.0 (https://creativecommons.org/licenses/by-nc/4.0/).
proxy_tools: (c) 2013 Armin Ronacher, adapted by Jonathan Tushman, BSD 3-Clause.
"""


def differences(*programs):
    """payload/: a .bsdiff for each folder and the mod's program that goes with it, which makes the second out of the
    folder's own; programs.json; Savage Wind's license"""
    pairs = [(Path(folder), Path(changed)) for folder, changed in zip(programs[::2], programs[1::2], strict=True)]
    versions = {install._savage_wind_version(folder) for folder, _ in pairs}
    if len(versions) > 1:
        raise SystemExit(f"Not all of the same version: {', '.join(sorted(versions))}")
    with ProcessPoolExecutor() as pool:
        made = list(pool.map(difference, *zip(*pairs)))
    shutil.rmtree(install.PAYLOAD, ignore_errors=True)
    install.PAYLOAD.mkdir()
    for own, differs in made:
        (install.PAYLOAD / own["diff"]).write_bytes(differs)
    known = {"savage_wind": versions.pop(), "programs": [own for own, _ in made]}
    (install.PAYLOAD / "programs.json").write_text(json.dumps(known, indent=1) + "\n", encoding="utf8")
    shutil.copyfile(pairs[0][0] / "LICENSE", install.PAYLOAD / "LICENSE")


def difference(folder, changed):
    """what install.payload says of the two programs, and what differs (half a minute, and 600 MB of memory)"""
    old, new = (folder / install.PROGRAM).read_bytes(), changed.read_bytes()
    was, now = hashlib.sha256(old).hexdigest(), hashlib.sha256(new).hexdigest()
    if f"f {was} {len(old)} {install.PROGRAM}\n" not in (folder / "sw-manifest.txt").read_text(encoding="utf8"):
        raise SystemExit(f"The savagewind.exe in {folder} isn't the one it came with")
    if install.MARK not in new or b".debug_info" in new[:4096]:
        raise SystemExit(f"{changed} doesn't have the mod, or still has its debug data")
    if _ids(old) - _ids(new):  # (another one: the game code Savage Wind built for its own program wouldn't load)
        raise SystemExit(f"{changed} isn't built from the same source as {folder}")
    return {"from": was, "to": now, "diff": f"{was[:8]}.bsdiff"}, bsdiff4.diff(old, new)


def _ids(program):
    return set(re.findall(rb"(?<=\0)[0-9a-f]{16}(?=\0)", program))


def licenses():
    """everyone's, in one file"""
    def text(package):
        d = distribution(package)
        found = [f for f in d.files if ".dist-info" in str(f) and re.search("licen[sc]e|copying", f.name, re.I)]
        return f"{d.metadata['Name']} {d.version}", "\n".join(f.read_text(encoding="utf8") for f in found)
    parts = [("Breath of the Wild x Archipelago", (ROOT / "LICENSE").read_text(encoding="utf8")),
             ("Savage Wind Recomp", (install.PAYLOAD / "LICENSE").read_text(encoding="utf8")),
             ("Roboto", (ROOT / "docs" / "fonts" / "Roboto-LICENSE.txt").read_text(encoding="utf8")),
             ("Microsoft Edge WebView2 SDK", (HERE / "WebView2-LICENSE.txt").read_text(encoding="utf8")),
             (f"Python {sys.version.split()[0]}", Path(sys.base_prefix, "LICENSE.txt").read_text(encoding="utf8")),
             *map(text, PACKAGES)]
    line = "=" * 100
    return ABOUT.format(version=build.version(), site=install.SITE) + "".join(
        f"\n{line}\n{name}\n{line}\n\n{words.strip()}\n" for name, words in parts)


def named():
    """what the tools import: they go in as they are, and PyInstaller doesn't look into them"""
    for p in (ROOT / "tools").glob("*.py"):
        for node in ast.walk(ast.parse(p.read_text(encoding="utf8"))):
            if isinstance(node, ast.Import):
                yield from (a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level:
                yield node.module
                if node.module == "PIL":
                    yield from (f"PIL.{a.name}" for a in node.names)


def main(*programs):
    shutil.rmtree(WORK, ignore_errors=True)
    if programs:
        differences(*programs)
    build.build()
    shown = re.findall(r'url\("\.\./(docs/img/[^"]+)"\)', (HERE / "page.html").read_text(encoding="utf8"))
    for pattern in [*TAKEN, *map(unquote, shown)]:  # (and the pictures the page shows)
        for p in sorted(ROOT.glob(pattern)):
            if p.is_file() and not (p.parent.name == "tools" and p.stem in OURS):
                to = FILES / p.relative_to(ROOT)
                to.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(p, to)
    (FILES / "launcher" / "LICENSES.txt").write_text(licenses(), encoding="utf8")
    number = tuple(map(int, build.version().split("."))) + (0,)
    (WORK / "about.txt").write_text(f"""VSVersionInfo(ffi=FixedFileInfo(filevers={number}, prodvers={number}), kids=[
        StringFileInfo([StringTable("040904B0", [StringStruct("FileDescription", "BotW Archipelago Launcher"),
            StringStruct("ProductName", "Breath of the Wild x Archipelago"), StringStruct("FileVersion", "{build.version()}"),
            StringStruct("ProductVersion", "{build.version()}"), StringStruct("OriginalFilename", "{NAME}.exe")])]),
        VarFileInfo([VarStruct("Translation", [1033, 1200])])])""", encoding="utf8")
    tools = {p.stem for p in (ROOT / "tools").glob("*.py")}
    args = [str(HERE / "launcher.py"), "--name", NAME, "--onefile", "--windowed", "--noconfirm", "--noupx",
            "--icon", str(HERE / "launcher.ico"), "--version-file", str(WORK / "about.txt"), "--paths", str(HERE),
            "--add-data", f"{FILES};.", "--distpath", str(ROOT / "dist"), "--workpath", str(WORK), "--specpath", str(WORK),
            "--collect-submodules", "evfl", "--log-level", "WARN"]
    args += [a for m in sorted(set(named())) if m.split(".")[0] not in tools for a in ("--hidden-import", m)]
    PyInstaller.__main__.run(args + [a for m in [*LEFT_OUT, *sorted(tools)] for a in ("--exclude-module", m)])
    out = ROOT / "dist" / f"{NAME}.exe"
    print(f"{out}\n{out.stat().st_size:,} bytes, sha256 {install.sha256(out)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
