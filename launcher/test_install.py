"""What the launcher does to a Savage Wind folder, on made-up ones. Needs launcher/requirements.txt.

    python -m unittest discover launcher
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock
from urllib.parse import unquote

import bsdiff4

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402
import launcher  # noqa: E402

VERSION = "9.9.9"
OFFICIAL = b"MZ Savage Wind" + bytes(range(256)) * 40
FORK = OFFICIAL.replace(b"\x20\x21", b"a fork's own")
MODDED, FORK_MODDED = (p.replace(b"\x10\x11", b"\x11\x10") + install.MARK for p in (OFFICIAL, FORK))
EARLIER, OWN, UNKNOWN = OFFICIAL + b"1" + install.MARK, b"MZ mine" + install.MARK, b"MZ something else"
LINE = f"{install.FLAG}={install.OVERLAY}"
ROOM = {"server": "", "slot": "", "password": "", "deathlink": False, "traplink": False, "ringlink": False}
PAGE = Path(install.__file__).with_name("page.html").read_text(encoding="utf8")


def sha(data):
    return hashlib.sha256(data).hexdigest()


class Folder(unittest.TestCase):
    """a Savage Wind set up with its game, Archipelago, and what the launcher carries"""
    def setUp(self):
        here = tempfile.TemporaryDirectory()
        self.addCleanup(here.cleanup)
        self.here = Path(here.name)
        self.sw, self.ap = self.here / "Savage Wind", self.here / "Archipelago"
        (self.sw / "extracted" / "romfs" / "System").mkdir(parents=True)
        (self.sw / "extracted" / "swgame.dll").write_bytes(b"the game's code")
        (self.sw / "sw-manifest.txt").write_text(f"version {VERSION}\nf 0 0 savagewind.exe\n", encoding="utf8")
        (self.sw / "save").mkdir()
        (self.sw / "save" / "game_data.sav").write_bytes(b"100 hours")
        self.exe, self.kept, self.flags = (self.sw / n for n in (install.PROGRAM, install.KEPT, install.FLAGS))
        self.exe.write_bytes(OFFICIAL)
        self.ap.mkdir()
        (self.ap / "ArchipelagoLauncher.exe").write_bytes(b"MZ")
        payload = self.here / "payload"
        payload.mkdir()
        known = {"official.bsdiff": (OFFICIAL, MODDED), "fork.bsdiff": (FORK, FORK_MODDED)}
        for name, (old, new) in known.items():
            (payload / name).write_bytes(bsdiff4.diff(old, new))
        (payload / "programs.json").write_text(json.dumps({"savage_wind": VERSION, "programs": [
            {"from": sha(old), "to": sha(new), "diff": name} for name, (old, new) in known.items()]}), encoding="utf8")
        world = self.here / "botwsw.apworld"
        world.write_bytes(b"the world")
        self.told, self.stop, self.made = [], threading.Event(), 0
        for name, value in {"PAYLOAD": payload, "WORLD": world, "HOME": self.here / "home",
                            "LOG": self.here / "home" / "install.log", "EARLIER": {sha(EARLIER)},
                            "SETTINGS": self.here / "home" / "launcher.json", "_make_files": self.make}.items():
            self.put(name, value)

    def put(self, name, value):
        patch = mock.patch.object(install, name, value)
        patch.start()
        self.addCleanup(patch.stop)

    def make(self, sw, tell, stop):
        """(in place of tools/build_overlay.py)"""
        tell("files", 1, 13, "the shops")
        (sw / install.OVERLAY).mkdir(exist_ok=True)
        (sw / install.OVERLAY / install.STAMP).write_text(install.version() + "\n", encoding="utf8")
        self.made += 1

    def install(self, again=False, ap=None):
        install.install(str(self.sw), str(self.ap) if ap is None else ap, lambda *how: self.told.append(how), self.stop, again)

    def steps(self):
        return {k: word for k, (_, word) in install.look(str(self.sw), str(self.ap))["steps"].items()}

    def refused(self, why, do, *args):
        with self.assertRaises(install.Problem) as caught:
            do(*args)
        self.assertEqual(caught.exception.why, why)
        return caught.exception.what


class FoldersTest(Folder):
    def test_the_folder_or_one_next_to_it(self):
        for chosen in (self.sw, self.sw / "extracted", self.here):
            self.assertEqual(install.savage_wind_in(chosen), str(self.sw))
        self.assertEqual(install.archipelago_in(self.ap), str(self.ap))
        self.refused("no_program", install.savage_wind_in, self.ap)
        self.refused("no_archipelago", install.archipelago_in, self.sw)

    def test_what_it_remembers(self):
        with mock.patch.object(install, "find_savage_wind", return_value="found"), \
                mock.patch.object(install, "find_archipelago", return_value=""), \
                mock.patch.object(install, "language", return_value="fr"):
            self.assertEqual(install.settings(), {"language": "fr", "savage_wind": "found", "archipelago": ""})
            install.keep({"language": "en", "savage_wind": str(self.sw), "archipelago": str(self.here / "gone")})
            self.assertEqual(install.settings(), {"language": "en", "savage_wind": str(self.sw), "archipelago": ""})
            install.SETTINGS.write_text("{", encoding="utf8")
            self.assertEqual(install.settings()["language"], "fr")

    def test_its_language_at_first(self):
        for windows, ours in (0x040C, "fr"), (0x0C0C, "fr"), (0x0409, "en"), (0x0407, "en"):  # France, Canada; US, Germany
            with mock.patch.object(install.ctypes, "windll") as windll:
                windll.kernel32.GetUserDefaultUILanguage.return_value = windows
                self.assertEqual(install.language(), ours)


class LookTest(Folder):
    def test_the_first_time(self):
        have = install.look(str(self.sw), "")
        self.assertEqual(have["steps"], {"game": ("done", "found"), "files": ("todo", "make"),
                                         "program": ("todo", "change"), "world": ("none", "optional")})
        self.assertEqual((have["ready"], have["removable"], have["have"]), (False, False, VERSION))

    def test_not_a_folder_for_the_mod(self):
        def game(sw=self.sw):
            have = install.look(str(sw), "")
            self.assertEqual([have["steps"][k][0] for k in ("files", "program")], ["wait", "wait"])
            self.assertFalse(have["ready"])
            return have["steps"]["game"][1]
        self.assertEqual(game(""), "choose")
        self.assertEqual(game(self.here / "nothing"), "no_program")
        (self.sw / "extracted" / "swgame.dll").unlink()
        self.assertEqual(game(), "not_set_up")
        (self.sw / "sw-manifest.txt").write_text("version 9.9.10\n", encoding="utf8")
        self.assertEqual(game(), "version")
        (self.sw / "sw-manifest.txt").unlink()
        self.assertEqual(game(), "no_version")
        self.refused("no_version", self.install)
        self.assertEqual(self.exe.read_bytes(), OFFICIAL)


class InstallTest(Folder):
    def test_all_of_it(self):
        self.flags.write_text("SAVAGEWIND_FPS=60\n", encoding="utf8")
        self.install()
        have = install.look(str(self.sw), str(self.ap))
        self.assertEqual({state for state, _ in have["steps"].values()}, {"done"})
        self.assertTrue(have["ready"] and have["removable"])
        self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (MODDED, OFFICIAL))
        self.assertEqual(self.flags.read_text(encoding="utf8"), f"SAVAGEWIND_FPS=60\n{LINE}\n")
        self.assertEqual((self.ap / "custom_worlds" / "botwsw.apworld").read_bytes(), b"the world")
        self.assertEqual([how[0] for how in self.told], ["files", "program", "world"])

    def test_only_what_is_left(self):
        self.install()
        self.install()
        self.assertEqual((self.made, len(self.told)), (1, 3))
        self.install(again=True)
        self.assertEqual(self.made, 2)
        self.flags.unlink()
        self.assertEqual(self.steps()["files"], "off")
        self.install()
        self.assertEqual((self.made, self.steps()["files"]), (2, "made"))
        self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (MODDED, OFFICIAL))

    def test_without_archipelago(self):
        self.install(ap="")
        self.assertTrue(install.look(str(self.sw), "")["ready"])

    def test_an_earlier_version(self):
        self.install()
        (self.sw / install.OVERLAY / install.STAMP).write_text("0.9\n", encoding="utf8")
        for note in (None, sha(EARLIER) + "\n"):  # one put there by hand; one the launcher put there itself
            self.exe.write_bytes(EARLIER)
            (self.sw / install.NOTE).unlink() if note is None else (self.sw / install.NOTE).write_text(note, encoding="utf8")
            self.put("EARLIER", set() if note else {sha(EARLIER)})
            self.assertEqual(self.steps()["program"], "rechange")
            self.install()
            self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (MODDED, OFFICIAL))
        self.assertEqual(self.made, 2)

    def test_a_known_fork(self):
        """the mod goes into it as it does into the official one, and it is the fork's that comes back"""
        self.exe.write_bytes(FORK)
        self.assertEqual(self.steps()["program"], "change")
        self.install()
        self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (FORK_MODDED, FORK))
        self.assertTrue(install.look(str(self.sw), "")["ready"])
        self.exe.write_bytes(OFFICIAL)  # (the official one put over it: that one is changed, and kept)
        self.install()
        self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (MODDED, OFFICIAL))
        self.exe.write_bytes(FORK)
        self.install()
        install.remove(self.sw)
        self.assertEqual((self.exe.read_bytes(), self.kept.exists()), (FORK, False))

    def test_again_without_the_original(self):
        self.install()
        self.kept.unlink()
        self.install(again=True)
        self.assertEqual((self.exe.read_bytes(), self.made), (MODDED, 2))

    def test_ones_own_build_stays(self):
        self.exe.write_bytes(OWN)
        self.assertEqual(self.steps()["program"], "own")
        self.install(again=True)
        self.assertEqual((self.exe.read_bytes(), self.kept.exists()), (OWN, False))
        have = install.look(str(self.sw), "")
        self.assertEqual((have["ready"], have["removable"]), (True, False))
        self.refused("no_original", install.remove, self.sw)
        self.assertTrue((self.sw / install.OVERLAY).is_dir())

    def test_an_unknown_program_stays(self):
        self.exe.write_bytes(UNKNOWN)
        self.refused("unknown", self.install)
        self.assertEqual((self.exe.read_bytes(), self.made, self.flags.exists()), (UNKNOWN, 0, False))

    def test_a_program_taken_away(self):
        self.install()
        self.exe.unlink()  # (by an antivirus)
        self.assertEqual(self.steps()["program"], "change")
        self.install()
        self.assertEqual((self.exe.read_bytes(), self.kept.read_bytes()), (MODDED, OFFICIAL))
        with mock.patch.object(install, "_change_program", lambda sw: None):
            self.exe.unlink()
            self.refused("taken", self.install)

    def test_what_stops_it(self):
        with mock.patch.object(install.start, "running", return_value=True):
            self.refused("running", self.install)
        with mock.patch.object(Path, "write_bytes", side_effect=PermissionError):
            self.refused("read_only", self.install)
        with mock.patch.object(install.shutil, "disk_usage", return_value=mock.Mock(free=1 << 30)):
            self.assertEqual(self.refused("no_room", self.install), {"need": install.ROOM})
        (install.PAYLOAD / "official.bsdiff").write_bytes(bsdiff4.diff(OFFICIAL, MODDED + b"?"))
        self.refused("damaged", self.install)
        self.assertEqual((self.exe.read_bytes(), self.kept.exists(), self.flags.exists()), (OFFICIAL, False, False))
        with mock.patch.object(install.shutil, "copyfile", side_effect=PermissionError):
            self.refused("world_held", install.put_world, str(self.ap))


class FilesTest(Folder):
    """tools/build_overlay.py for real, in its own process (that game has no files: it can't go far)"""
    def setUp(self):
        real = install._make_files
        super().setUp()
        self.put("_make_files", real)

    def test_it_fails(self):
        self.assertIn("Error", self.refused("tool", self.install)["detail"])
        self.assertIn("Traceback", install.LOG.read_text(encoding="utf8"))
        self.assertEqual(self.told[0][:3], ("files", 1, 13))
        self.assertEqual((self.exe.read_bytes(), self.flags.exists()), (OFFICIAL, False))

    def test_it_is_stopped(self):
        self.stop.set()
        self.refused("stopped", self.install)
        self.assertEqual((self.exe.read_bytes(), self.flags.exists()), (OFFICIAL, False))


class RemoveTest(Folder):
    def test_as_it_was(self):
        before = sorted(p.relative_to(self.sw) for p in self.sw.rglob("*"))
        self.install()
        (self.sw / install.PICTURES).mkdir()
        install.remove(self.sw)
        self.assertEqual(sorted(p.relative_to(self.sw) for p in self.sw.rglob("*")), before)
        self.assertEqual(self.exe.read_bytes(), OFFICIAL)
        self.assertFalse(install.look(str(self.sw), "")["removable"])

    def test_the_other_launch_options_stay(self):
        self.flags.write_text("# mine\nSAVAGEWIND_FPS=60\n", encoding="utf8")
        self.install()
        install.remove(self.sw)
        self.assertEqual(self.flags.read_text(encoding="utf8"), "# mine\nSAVAGEWIND_FPS=60\n")

    def test_a_linked_folder_keeps_what_is_in_it(self):
        elsewhere = self.here / "elsewhere"
        elsewhere.mkdir()
        (elsewhere / install.STAMP).write_text(install.version(), encoding="utf8")
        subprocess.run(["cmd", "/c", "mklink", "/J", str(self.sw / install.OVERLAY), str(elsewhere)],
                       check=True, capture_output=True)
        self.install()
        self.assertEqual(self.made, 0)
        install.remove(self.sw)
        self.assertFalse(os.path.lexists(self.sw / install.OVERLAY))
        self.assertTrue((elsewhere / install.STAMP).is_file())

    def test_after_an_update_of_savage_wind(self):
        self.install()
        newer = OFFICIAL + b"9.9.10"
        self.exe.write_bytes(newer)
        (self.sw / "sw-manifest.txt").write_text("version 9.9.10\n", encoding="utf8")
        have = install.look(str(self.sw), "")
        self.assertEqual((have["steps"]["game"][1], have["removable"]), ("version", True))
        install.remove(self.sw)
        self.assertEqual((self.exe.read_bytes(), self.kept.exists(), self.flags.exists()), (newer, False, False))

    def test_not_while_it_runs(self):
        self.install()
        with mock.patch.object(install.start, "running", return_value=True):
            self.refused("running", install.remove, self.sw)
        self.assertEqual(self.exe.read_bytes(), MODDED)


class PlayTest(Folder):
    def play(self, **room):
        with mock.patch.object(install.start.subprocess, "Popen") as popen:
            install.play(str(self.sw), ROOM | room)
        self.assertEqual(popen.call_args.args, ([str(self.exe)],))
        return install.start.read_settings(str(self.sw))

    def test_in_a_room(self):
        (self.sw / "savagewind.ini").write_text("volume = 0.5\nap_autoconnect = 0\n", encoding="utf8")
        have = self.play(server=" archipelago.gg:51234 ", slot="Link", password="p", traplink=True)
        self.assertEqual(have, {"volume": "0.5", "ap_autoconnect": "1", "ap_server": "archipelago.gg:51234", "ap_slot": "Link",
                                "ap_password": "p", "ap_deathlink": "0", "ap_traplink": "1", "ap_ringlink": "0"})
        self.assertEqual(install.room(str(self.sw)), ROOM | {"server": "archipelago.gg:51234", "slot": "Link",
                                                             "password": "p", "traplink": True})

    def test_the_address(self):
        for typed, server in (("localhost", "localhost:38281"), ("/connect archipelago.gg:5", "archipelago.gg:5"),
                              ("wss://archipelago.gg:5", "wss://archipelago.gg:5"), ("", "")):
            self.assertEqual(self.play(server=typed, slot="Link")["ap_server"], server)

    def test_what_is_missing(self):
        for why, room in (("no_slot", {"server": "localhost"}), ("characters", {"server": "localhost", "slot": "a\nb"}),
                          ("web_page", {"server": "https://archipelago.gg/room/x", "slot": "Link"})):
            self.refused(why, install.play, str(self.sw), ROOM | room)
        self.assertFalse((self.sw / "savagewind.ini").exists())
        with mock.patch.object(install.start, "running", return_value=True):
            self.refused("running", install.play, str(self.sw), ROOM)

    def test_a_rooms_link(self):
        self.assertEqual(install.room_of(" archipelago://Zelda%20%26%20Co:None@archipelago.gg:5?game=x "),
                         {"server": "archipelago.gg:5", "slot": "Zelda & Co", "password": ""})
        self.refused("not_a_link", install.room_of, "https://archipelago.gg/room/x")


class ReleaseTest(unittest.TestCase):
    def newer(self, tag):
        answer = mock.MagicMock()
        answer.__enter__.return_value.read.return_value = json.dumps({"tag_name": tag}).encode()
        with mock.patch.object(install, "version", return_value="1.9.0"), \
                mock.patch.object(install.urllib.request, "urlopen", return_value=answer):
            return install.newer()

    def test_newer(self):
        self.assertEqual([self.newer(tag) for tag in ("v1.10.0", "v1.9.0", "v1.8.5", "nightly")], ["1.10.0", "", "", ""])
        with mock.patch.object(install.urllib.request, "urlopen", side_effect=OSError):
            self.assertEqual(install.newer(), "")


class WebView2Test(unittest.TestCase):
    """which one the window is made with"""
    def setUp(self):
        here = tempfile.TemporaryDirectory()
        self.addCleanup(here.cleanup)
        self.there = Path(here.name, "Microsoft", "EdgeWebView", "Application")
        for version in ("99.0.1.1", "159.0.4402.8", "159.0.4402.78", "160.0.1.1"):
            (self.there / version).mkdir(parents=True)
            if version != "160.0.1.1":  # (a folder that an update left empty)
                (self.there / version / "msedgewebview2.exe").touch()
        self.enterContext(mock.patch.dict(os.environ, {"ProgramFiles(x86)": here.name, "ProgramFiles": here.name + "/no",
                                                       "LOCALAPPDATA": here.name + "/no"}))

    def used(self, runs):
        with mock.patch.object(launcher, "runs", runs):
            return launcher.webview2()

    def test_the_one_windows_names(self):
        self.assertEqual(self.used(lambda folder=None: True), "")

    def test_the_newest_there_when_that_one_is_gone(self):
        self.assertEqual(self.used(lambda folder=None: bool(folder)), str(self.there / "159.0.4402.78"))
        self.assertEqual(self.used(lambda folder=None: (folder or "").endswith("99.0.1.1")), str(self.there / "99.0.1.1"))

    def test_none(self):
        self.assertIsNone(self.used(lambda folder=None: False))

    def test_its_loader_answers(self):
        self.assertFalse(launcher.runs(str(self.there / "160.0.1.1")))


class PageTest(unittest.TestCase):
    """the page has a sentence, in each language, for every word it can be given"""
    def test_every_word(self):
        source = Path(install.__file__).read_text(encoding="utf8")
        words = set(re.findall(r'Problem\("(\w+)"', source)) - {"not_a_link"}  # (a wrong link pasted says nothing)
        for one, other in re.findall(r'"(?:done|todo|bad|none)", "(\w+)"(?: if \w+ else "(\w+)")?', source):
            words |= {one, other} - {"found", ""}
        self.assertGreaterEqual(len(words), 30)
        for text in PAGE[PAGE.index("\n  en: {"):PAGE.index("\n};\n")].split("\n  fr: {"):
            self.assertEqual([word for word in sorted(words) if not re.search(rf"\b{word}: ", text)], [])

    def test_its_fonts_and_pictures(self):
        used = re.findall(r'url\("(\.\./[^"]+)"\)', PAGE)
        self.assertGreaterEqual(len(used), 6)
        self.assertEqual([u for u in used if not (Path(install.__file__).parent / unquote(u)).is_file()], [])

    def test_the_tools_names(self):
        import build_overlay
        self.assertEqual((build_overlay.FOLDER, build_overlay.STAMP), (install.OVERLAY, install.STAMP))
        steps = [what for _, what in build_overlay.STEPS]
        steps += re.findall(r'/\{count}\] ([^"{]+)"', Path(build_overlay.__file__).read_text(encoding="utf8"))
        self.assertEqual(len(steps), len(build_overlay.STEPS) + 2)
        for what in steps:
            self.assertIn(f'"{what}": "', PAGE)
        starts = re.search(r"STARTS = \[([^\]]+)\]", PAGE)[1].split(",")
        self.assertEqual(len(starts), len(steps) + 1)


if __name__ == "__main__":
    unittest.main()
