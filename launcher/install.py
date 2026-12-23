"""What the launcher does, apart from its window: puts the mod into a Savage Wind folder, takes it out of it, starts the
game in a room. Neither the game nor Savage Wind comes with it: the player's own savagewind.exe is changed
(payload/*.bsdiff: what differs), and the changed game files are made from the player's own (tools/build_overlay.py)."""
import contextlib
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
import urllib.request
import winreg
from pathlib import Path

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))  # the repository; the .exe has the same
sys.path.insert(0, str(ROOT / "tools"))
from world import start, version  # noqa: E402

WORLD, PAYLOAD = ROOT / "botwsw.apworld", ROOT / "launcher" / "payload"  # (launcher/build_launcher.py makes the second)
HOME = Path(os.environ.get("BOTW_AP_LAUNCHER") or Path(os.environ["APPDATA"], "BotW Archipelago Launcher"))
SETTINGS, LOG = HOME / "launcher.json", HOME / "install.log"
SITE = "https://github.com/Kyursola/ZeldaBotWArchipelago"
LATEST = "https://api.github.com/repos/Kyursola/ZeldaBotWArchipelago/releases/latest"

# in the Savage Wind folder
PROGRAM, KEPT = "savagewind.exe", "savagewind.stock.exe"  # the program, and the original while the mod is in
OVERLAY, STAMP, PICTURES = "ap_overlay", ".version", "ap_pictures"  # (tools/build_overlay.py's, korok_pictures.py's)
FLAGS, FLAG = "launch-flags.txt", "SAVAGEWIND_ROMFS_OVERLAY"
NOTE = "ap_launcher.txt"  # the sha256 of the program the launcher put there: that one can be replaced
MARK = b"ap_autoconnect"  # (a setting of the mod's: in any program that has it)
EARLIER = {  # the programs of the versions before: 1.0.0's (Savage Wind, the BLSS fork, the one given without a launcher),
    # BOTWArchipelago 0.8's
    "25d9bbf57fb856c80f57d2ffbac6c96f19a5def3b8e2e5ec6518e88617918026",
    "cc93b40cbeea82b280c3bc4970ddbb4c45e7b3323d7d315263f15adc59cf071f",
    "06c5dbd2de4aee2d85b71ec9d139d4a31185a596bad3c935d73a98bfb1e958e8",
    "f1ec91302b4564ffccddc20f19876884f36b87133f53670362fc4585222d0450"}
ROOM = 3  # GB: the changed files, and some
LINKS = "deathlink", "traplink", "ringlink"
QUIET, LOW = 0x08000000, 0x00004000  # CREATE_NO_WINDOW, BELOW_NORMAL_PRIORITY_CLASS


class Problem(Exception):
    """what the player has to put right: the word page.html has a sentence for, and what goes in it"""
    def __init__(self, why, **what):
        super().__init__(why)
        self.why, self.what = why, what


def sha256(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def payload():
    """{savage_wind: the version the mod is for, programs: [{from: the sha256 of a program the mod goes into, to: of what it
    becomes, diff: the file that has what differs}]}: the released one, and other builds of that version"""
    return json.loads((PAYLOAD / "programs.json").read_text(encoding="utf8"))


def _known(sha, key="from"):
    """the one of those with this sha256: before the mod, or (key "to") with it"""
    return next((p for p in payload()["programs"] if p[key] == sha), None)


# ---- the folders
def savage_wind_in(folder):
    """Savage Wind's folder, from the one chosen: that one, the one around it or the one in it"""
    for p in (Path(folder), Path(folder).parent, Path(folder) / "Savage Wind"):
        if (p / PROGRAM).is_file() or (p / KEPT).is_file():
            return str(p)
    raise Problem("no_program")


def archipelago_in(folder):
    for p in (Path(folder), Path(folder).parent):
        if (p / "ArchipelagoLauncher.exe").is_file() or (p / "Launcher.py").is_file():
            return str(p)
    raise Problem("no_archipelago")


def _first(find, folders):
    for p in folders:
        with contextlib.suppress(Problem, OSError):
            return find(p)
    return ""


def find_savage_wind():
    """the one next to the launcher, or where people put it; "" when there is none"""
    here = Path(sys.executable if hasattr(sys, "frozen") else __file__).resolve().parent
    around = [Path.home() / d for d in ("Desktop", "Downloads", "Documents", "Games")]
    around += [Path(d) for d in ("C:/", "C:/Games", "D:/", "D:/Games")]
    return _first(savage_wind_in, [here, *(p / "Savage Wind" for p in around)])


def find_archipelago():
    """where its installer put it: it opens the archipelago:// links"""
    places = [Path(os.environ.get("PROGRAMDATA", "C:/ProgramData"), "Archipelago")]
    with contextlib.suppress(OSError):
        opens = winreg.QueryValue(winreg.HKEY_CLASSES_ROOT, r"archipelago\shell\open\command")
        places.insert(0, Path(re.match(r'"?([^"]+?\.exe)', opens)[1]).parent)
    return _first(archipelago_in, places)


# ---- where the mod is at
def _savage_wind_version(sw):
    """as its list of files says"""
    with contextlib.suppress(OSError):
        with open(sw / "sw-manifest.txt", encoding="utf8", errors="replace") as f:
            return next((line.split()[1] for line in f if line.startswith("version ")), "")
    return ""


def _flags(sw):
    """its launch options, without the mod's"""
    p = sw / FLAGS
    lines = p.read_text(encoding="utf8", errors="surrogateescape").splitlines() if p.is_file() else []
    return [line for line in lines if line.split("=")[0].strip() != FLAG], f"{FLAG}={OVERLAY}" in lines


def _game(sw, want):
    if not sw:
        return "todo", "choose"
    sw = Path(sw)
    if not (sw / PROGRAM).is_file() and not (sw / KEPT).is_file():
        return "bad", "no_program"
    have = _savage_wind_version(sw)
    if have != want:
        return "bad", "version" if have else "no_version"
    if not (sw / "extracted" / "romfs" / "System").is_dir() or not (sw / "extracted" / "swgame.dll").is_file():
        return "bad", "not_set_up"
    return "done", "found"


def _files(sw):
    try:
        have = (sw / OVERLAY / STAMP).read_text(encoding="utf8").strip()
    except OSError:
        return "todo", "make", ""
    if have != version():
        return "todo", "remake", have
    return ("done", "made", have) if _flags(sw)[1] else ("todo", "off", have)


def _has_mod(program):
    return MARK in program.read_bytes()


def _program(sw):
    exe, kept = sw / PROGRAM, sw / KEPT
    if not exe.is_file():  # (taken away by an antivirus, or stopped halfway: the original is there)
        return ("todo", "change") if _known(sha256(kept)) else ("bad", "unknown")
    have = sha256(exe)
    if _known(have, "to"):
        return "done", "changed"
    if _known(have):
        return "todo", "change"
    note = sw / NOTE
    ours = EARLIER | {note.read_text(encoding="utf8").strip()} if note.is_file() else EARLIER
    if have in ours and kept.is_file() and _known(sha256(kept)):
        return "todo", "rechange"
    return ("done", "own") if _has_mod(exe) else ("bad", "unknown")


def _world(ap):
    if not ap:
        return "none", "optional"
    there = Path(ap, "custom_worlds", WORLD.name)
    return ("done", "installed") if there.is_file() and sha256(there) == sha256(WORLD) else ("todo", "install")


def _removable(sw):
    """is something of the mod's in the folder, and a program without it to leave there?"""
    exe, kept = sw / PROGRAM, sw / KEPT
    if exe.is_file() and not _has_mod(exe):  # (never changed, or an update of Savage Wind put its own back)
        return (sw / OVERLAY).is_dir() or _flags(sw)[1]
    return kept.is_file() and not _has_mod(kept)


def look(sw, ap):
    """for each step its state - done, todo, bad, or none: it can be left - and the word page.html says it with"""
    want, waits = payload()["savage_wind"], ("wait", "wait")
    game = _game(sw, want)
    ok = game[0] == "done"
    files = _files(Path(sw)) if ok else (*waits, "")
    steps = {"game": game, "files": files[:2], "program": _program(Path(sw)) if ok else waits, "world": _world(ap)}
    return {"steps": steps, "want": want, "have": _savage_wind_version(Path(sw)) if sw else "",
            "made_by": files[2], "ready": ok and all(steps[k][0] == "done" for k in ("files", "program")),
            "removable": bool(sw) and _removable(Path(sw))}


# ---- the mod in
def _closed(sw):
    exe = sw / PROGRAM
    if exe.is_file() and start.running(str(exe)):
        raise Problem("running")


def _writable(sw):
    probe = sw / "ap_launcher.tmp"
    try:
        probe.write_bytes(b"")
        probe.unlink()
    except OSError:
        raise Problem("read_only") from None


def _patiently(do, *args):
    """an antivirus holds a new program for a moment"""
    for tries in range(20):
        try:
            return do(*args)
        except PermissionError:
            if tries == 19:
                raise
            time.sleep(0.25)


def _change_program(sw):
    """what differs, added to the original; that one is kept"""
    import bsdiff4  # (here: it is the only one who needs it)
    exe, kept, new = sw / PROGRAM, sw / KEPT, sw / (PROGRAM + ".new")
    is_original = exe.is_file() and _known(sha256(exe))
    original = exe if is_original else kept
    own = _known(sha256(original))
    changed = bsdiff4.patch(original.read_bytes(), (PAYLOAD / own["diff"]).read_bytes())
    if hashlib.sha256(changed).hexdigest() != own["to"]:
        raise Problem("damaged")
    new.write_bytes(changed)
    if is_original:
        _patiently(os.replace, exe, kept)
    _patiently(os.replace, new, exe)
    (sw / NOTE).write_text(own["to"] + "\n", encoding="utf8")


def make_files(sw, log):
    """(in a process of its own, launcher.py --files: a minute of a whole processor, and the window lives on)"""
    with open(log, "w", encoding="utf8", buffering=1) as f, contextlib.redirect_stdout(f), contextlib.redirect_stderr(f):
        try:
            import build_overlay
            build_overlay.main(sw)
            return 0
        except SystemExit as e:
            print(e.code)
        except BaseException:
            traceback.print_exc()
        return 1


def _make_files(sw, tell, stop):
    HOME.mkdir(parents=True, exist_ok=True)
    me = [sys.executable] if hasattr(sys, "frozen") else [sys.executable, str(Path(__file__).with_name("launcher.py"))]
    LOG.write_text("", encoding="utf8")
    work = subprocess.Popen([*me, "--files", str(sw), str(LOG)], creationflags=QUIET | LOW)
    ended = None
    with open(LOG, encoding="utf8", errors="replace") as f:
        while ended is None:
            time.sleep(0.1)
            if stop.is_set():
                subprocess.run(f"taskkill /F /T /PID {work.pid}", creationflags=QUIET, capture_output=True)
                work.wait()
                shutil.rmtree(sw / (OVERLAY + ".new"), ignore_errors=True)
                raise Problem("stopped")
            ended = work.poll()  # (before the reading: its last words are read too)
            for how in re.finditer(r"^\[(\d+)/(\d+)\] (.+)", f.read(), re.M):
                tell("files", int(how[1]), int(how[2]), how[3])
    if ended:
        lines = [line for line in LOG.read_text(encoding="utf8", errors="replace").splitlines() if line.strip()]
        raise Problem("tool", detail=lines[-1][:150] if lines else f"exit code {ended}")


def _write_flags(sw, on):
    lines = _flags(sw)[0] + [f"{FLAG}={OVERLAY}"] * on
    if lines:
        (sw / FLAGS).write_text("\n".join(lines) + "\n", encoding="utf8", errors="surrogateescape", newline="\n")
    else:
        (sw / FLAGS).unlink(missing_ok=True)


def install(sw, ap, tell, stop, again=False):
    """what is left to do (again: the files and the world too). The program is changed once the files are ready: if it stops
    before that, Savage Wind is as it was. tell(step, how far, out of, what) as it goes; stop: an Event that ends it"""
    now = look(sw, ap)["steps"]
    for step in ("game", "program"):
        if now[step][0] != "done" and now[step][0] != "todo":
            raise Problem(now[step][1])
    sw = Path(sw)
    _closed(sw)
    _writable(sw)
    if again or now["files"][1] in ("make", "remake"):
        if not (sw / OVERLAY).is_dir() and shutil.disk_usage(sw).free < ROOM << 30:
            raise Problem("no_room", need=ROOM)
        _make_files(sw, tell, stop)
    if now["program"][0] == "todo":  # (its sha256 says whether it is the right one: there is no "again" for it)
        tell("program", 0, 1, "")
        _closed(sw)
        _change_program(sw)
    _write_flags(sw, True)
    if ap and (again or now["world"][0] == "todo"):
        tell("world", 0, 1, "")
        put_world(ap)
    if _program(sw)[0] != "done":
        raise Problem("taken")


def put_world(ap):
    there = Path(ap, "custom_worlds")
    try:
        there.mkdir(exist_ok=True)
        shutil.copyfile(WORLD, there / WORLD.name)
    except PermissionError:
        raise Problem("world_held") from None


# ---- and out
def remove(sw):
    """the original program back, the changed files gone; the saves and the rooms' notes stay"""
    sw = Path(sw)
    exe, kept = sw / PROGRAM, sw / KEPT
    _closed(sw)
    _writable(sw)
    if not _removable(sw):
        raise Problem("no_original")
    if not exe.is_file() or _has_mod(exe):
        _patiently(os.replace, kept, exe)
    elif kept.is_file() and _known(sha256(kept)):  # (the program is already another one of Savage Wind's)
        kept.unlink()
    _write_flags(sw, False)
    (sw / NOTE).unlink(missing_ok=True)
    for name in (OVERLAY, OVERLAY + ".new", OVERLAY + ".old", PICTURES):
        p = sw / name
        if os.path.lexists(p):
            os.rmdir(p) if _is_link(p) else shutil.rmtree(p)


def _is_link(p):
    """a folder that is only a link to another: what it leads to isn't ours to delete"""
    return bool(os.lstat(p).st_file_attributes & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


# ---- the game
@contextlib.contextmanager
def outside():
    """(another program starts: without the launcher's own libraries on its way, nor its word that it is one of them)"""
    if not hasattr(sys, "frozen"):
        yield
        return
    own = {k: os.environ.pop(k) for k in list(os.environ) if k.startswith("_PYI_")}
    ctypes.windll.kernel32.SetDllDirectoryW(None)
    try:
        yield
    finally:
        ctypes.windll.kernel32.SetDllDirectoryW(sys._MEIPASS)
        os.environ.update(own)


def room(sw):
    """the room savagewind.ini has"""
    have = start.read_settings(str(sw)) if sw else {}
    return {k: have.get(f"ap_{k}", "") for k in ("server", "slot", "password")} | \
        {k: have.get(f"ap_{k}", "0") not in ("0", "") for k in LINKS}


def room_of(link):
    """the same, out of a room page's link (archipelago://...)"""
    try:
        return {k[len("ap_"):]: v for k, v in start.room(link.strip()).items() if k != "ap_autoconnect"}
    except ValueError:
        raise Problem("not_a_link") from None


def play(sw, room):
    """the game, in that room; with no server it starts without one: there is its own menu, later"""
    server, slot = room["server"].strip().removeprefix("/connect").strip(), room["slot"].strip()
    values = {"ap_server": server, "ap_slot": slot, "ap_password": room["password"]}
    values |= {f"ap_{k}": int(bool(room[k])) for k in LINKS}
    if server:
        if "/" in re.sub("^wss?://", "", server):
            raise Problem("web_page")
        if not slot:
            raise Problem("no_slot")
        values["ap_autoconnect"] = 1
        if not re.search(r":\d+$", server):
            values["ap_server"] += f":{start.PORT}"
    try:
        with outside():
            start.play(str(sw), values)
    except ValueError:
        raise Problem("characters") from None
    except FileNotFoundError:
        raise Problem("no_program") from None
    except RuntimeError:
        raise Problem("running") from None


# ---- the launcher's own
def language():
    """the launcher's at first: French on a French Windows, English on any other"""
    return "fr" if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF == 0x0C else "en"  # LANG_FRENCH


def settings():
    try:
        have = json.loads(SETTINGS.read_text(encoding="utf8"))
    except (OSError, ValueError):
        have = {}
    for key, find in (("savage_wind", find_savage_wind), ("archipelago", find_archipelago)):
        if not have.get(key) or not os.path.isdir(have[key]):
            have[key] = find()
    return {"language": language(), **have}


def keep(have):
    HOME.mkdir(parents=True, exist_ok=True)
    SETTINGS.write_text(json.dumps(have, indent=1), encoding="utf8")


def newer():
    """the mod's latest release when it is after this one; "" when it isn't, or without a network"""
    def number(tag):
        return [int(n) for n in re.findall(r"\d+", tag)]
    try:
        ask = urllib.request.Request(LATEST, headers={"User-Agent": "BotW-Archipelago-Launcher"})
        with urllib.request.urlopen(ask, timeout=10) as r:
            tag = json.load(r)["tag_name"].removeprefix("v")
        return tag if number(tag) > number(version()) else ""
    except (OSError, ValueError, KeyError):
        return ""
