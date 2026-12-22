"""Archipelago's Launcher: the button that starts the game, and a room's link."""
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from worlds.LauncherComponents import components

from .. import BotWSettings, start, start_game
from ..items import GAME

LINK = f"archipelago://Zelda%20%26%20Co:None@archipelago.gg:51234?game={GAME}&room=abc"
INI = "# Savage Wind settings\nvolume = 0.5\nap_server = localhost:38281\nap_password = old\ndisplay = 2 \udce9cran\n"


class StartTest(unittest.TestCase):
    def setUp(self):
        here = tempfile.TemporaryDirectory()
        self.addCleanup(here.cleanup)
        self.folder = Path(here.name)
        (self.folder / "savagewind.exe").write_bytes(b"MZ")
        self.ini = self.folder / "savagewind.ini"

    def test_a_rooms_link(self):
        self.assertEqual(start.room(LINK), {"ap_server": "archipelago.gg:51234", "ap_slot": "Zelda & Co",
                                            "ap_password": "", "ap_autoconnect": 1})
        room = start.room("archipelago://Link:p%40ss@localhost")
        self.assertEqual((room["ap_server"], room["ap_password"]), ("localhost:38281", "p@ss"))
        for wrong in ("https://archipelago.gg/room/abc", "archipelago://", "archipelago://Link:None@host:port"):
            with self.assertRaises(ValueError):
                start.room(wrong)

    def test_the_other_settings_stay(self):
        self.ini.write_text(INI, encoding="utf8", errors="surrogateescape")
        start.write_settings(self.folder, start.room(LINK))
        text = self.ini.read_text(encoding="utf8", errors="surrogateescape")
        self.assertEqual(text, INI.replace("localhost:38281", "archipelago.gg:51234").replace("= old", "= ")
                         + "ap_slot = Zelda & Co\nap_autoconnect = 1\n")
        self.assertEqual(start.read_settings(self.folder)["volume"], "0.5")

    def test_a_link_only_sets_the_room(self):
        self.ini.write_text(INI, encoding="utf8", errors="surrogateescape")
        with self.assertRaises(ValueError):
            start.write_settings(self.folder, start.room("archipelago://Link%0Avolume = 9:None@localhost:1"))
        self.assertEqual(self.ini.read_text(encoding="utf8", errors="surrogateescape"), INI)

    def test_the_launcher_starts_it(self):
        mine = [c for c in components if c.game_name == GAME and c.supports_uri]
        self.assertEqual([c.func for c in mine], [start_game])
        folder = BotWSettings.SavageWindFolder(self.folder)
        self.assertTrue(folder.exists())
        self.assertFalse(BotWSettings.SavageWindFolder(self.folder / "elsewhere").exists())
        with mock.patch.object(start.subprocess, "Popen") as popen:
            start.play(str(folder), start.room(LINK))
        self.assertEqual(popen.call_args.args, ([str(self.folder / "savagewind.exe")],))
        self.assertEqual(start.read_settings(self.folder)["ap_slot"], "Zelda & Co")

    def test_not_while_it_runs(self):
        with mock.patch.object(start, "running", return_value=True), mock.patch.object(start.subprocess, "Popen") as popen:
            with self.assertRaises(RuntimeError):
                start.play(str(self.folder), start.room(LINK))
        self.assertFalse(popen.called or self.ini.exists())
