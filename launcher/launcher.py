"""The launcher: a window that puts the mod into Savage Wind and starts the game in your room. The window is page.html;
what it does is install.py's.

    python launcher/launcher.py

It needs launcher/requirements.txt, and launcher/payload: launcher/build_launcher.py makes that, and the .exe.
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import traceback
from ctypes import wintypes
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install  # noqa: E402

TITLE = "Breath of the Wild x Archipelago"
SIZE, SMALLEST = (1200, 700), (840, 490)  # (page.html is drawn for the first, and grows and shrinks with the window)
WEBVIEW2 = "https://developer.microsoft.com/microsoft-edge/webview2/"
OPENS = {"github": install.SITE, "yaml": "https://kyursola.github.io", "release": install.SITE + "/releases/latest",
         "archipelago": "https://github.com/ArchipelagoMW/Archipelago/releases/latest",
         "savage_wind": "https://github.com/Revivedx/SavageWindRecomp/releases/tag/v{want}",
         "licenses": str(install.ROOT / "launcher" / "LICENSES.txt"), "log": str(install.LOG)}
user32, kernel32 = ctypes.windll.user32, ctypes.WinDLL("kernel32", use_last_error=True)


def answer(do):
    """what the page gets: all it shows, and the problem if there was one"""
    def asked(self, *args):
        problem = None
        try:
            do(self, *args)
        except install.Problem as e:
            problem = {"why": e.why, **e.what}
        except Exception as e:
            traceback.print_exc()
            problem = {"why": "other", "detail": str(e) or type(e).__name__}
        return self._all() | {"problem": problem}
    return asked


class Api:
    """what page.html can ask for (pywebview.api): each call runs in a thread of its own"""
    def __init__(self):
        self._window, self._have, self._stop, self._work = None, install.settings(), threading.Event(), threading.Lock()

    def _all(self):
        sw, ap = self._have["savage_wind"], self._have["archipelago"]
        return install.look(sw, ap) | {"savage_wind": sw, "archipelago": ap, "language": self._have["language"],
                                       "version": install.version()}

    def _tell(self, *how):
        if not self._stop.is_set():
            self._window.run_js(f"progress({json.dumps(how)})")

    @answer
    def look(self):
        pass

    @answer
    def choose(self, which):
        """a folder, in Windows' own window"""
        import webview
        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=self._have[which])
        if chosen:
            find = install.savage_wind_in if which == "savage_wind" else install.archipelago_in
            self._have[which] = find(chosen[0])
            install.keep(self._have)

    @answer
    def install(self, again=False):
        with self._work:
            install.install(self._have["savage_wind"], self._have["archipelago"], self._tell, self._stop, again)
            install.keep(self._have)

    @answer
    def remove(self):
        with self._work:
            install.remove(self._have["savage_wind"])

    @answer
    def play(self, room):
        install.play(self._have["savage_wind"], room)

    def speak(self, language):
        self._have["language"] = language
        install.keep(self._have)

    def room(self):
        return install.room(self._have["savage_wind"])

    def room_of(self, link):
        """a room's link, taken apart; None when it isn't one"""
        try:
            return install.room_of(link)
        except install.Problem:
            return None

    def newer(self):
        return install.newer()

    def open(self, what):
        with install.outside():
            if what == "setup":  # (Savage Wind's own window, to set up its game files)
                sw = Path(self._have["savage_wind"])
                own = sw / "Savage Wind Configuration.exe"
                subprocess.Popen([own if own.is_file() else sw / install.PROGRAM], cwd=sw)
            else:
                os.startfile(OPENS[what].format(want=install.payload()["savage_wind"]))


# ---- the window
def dress(window):
    """the title bar as dark as the slate's stone (Windows 11 has it take a colour), and all of it on the screen"""
    form = window.native
    handle = form.Handle.ToInt32()
    for what, value in (20, 1), (35, 0x141414), (36, 0xD3DEE2):  # dark; its colour; its title's, 0xBBGGRR
        ctypes.windll.dwmapi.DwmSetWindowAttribute(handle, what, ctypes.byref(ctypes.c_int(value)), 4)
    area, whole, inside = wintypes.RECT(), wintypes.RECT(), wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(area), 0)  # SPI_GETWORKAREA: without the task bar
    user32.GetWindowRect(handle, ctypes.byref(whole))
    user32.GetClientRect(handle, ctypes.byref(inside))
    room, dots = (area.right - area.left, area.bottom - area.top), user32.GetDpiForWindow(handle) / 96
    around = whole.right - whole.left - inside.right, whole.bottom - whole.top - inside.bottom  # (its borders, its title)
    w, h = (min(int(n * dots) + a, r) for n, a, r in zip(SIZE, around, room))
    x, y = area.left + (room[0] - w) // 2, area.top + (room[1] - h) // 2
    user32.SetWindowPos(handle, 0, x, y, w, h, 0x14)  # SWP_NOZORDER | SWP_NOACTIVATE


def say(text):
    return user32.MessageBoxW(None, text, TITLE, 0x40)


def has_webview2():
    import winreg
    key = r"SOFTWARE\{}Microsoft\EdgeUpdate\Clients\{{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}}"
    machine, user = winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER
    for root, part in ((machine, "WOW6432Node\\"), (machine, ""), (user, "")):
        try:
            with winreg.OpenKey(root, key.format(part)) as k:
                if winreg.QueryValueEx(k, "pv")[0] not in ("", "0.0.0.0"):
                    return True
        except OSError:
            pass
    return False


def main():
    kernel32.CreateMutexW(None, False, install.HOME.as_posix())  # (one launcher for these settings; held until the end)
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        there = user32.FindWindowW(None, TITLE)
        user32.ShowWindow(there, 9)  # SW_RESTORE
        user32.SetForegroundWindow(there)
        return 0
    if not install.PAYLOAD.is_dir():
        say("launcher/payload is missing: launcher/build_launcher.py makes it.")
        return 1
    if not has_webview2():
        say("The launcher needs Microsoft Edge WebView2, which this PC doesn't have. Its page opens now.\n\n"
            "Le launcher a besoin de Microsoft Edge WebView2, absent de ce PC. Sa page va s'ouvrir.")
        os.startfile(WEBVIEW2)
        return 1
    import webview
    api = Api()
    page = f'{(install.ROOT / "launcher" / "page.html").as_uri()}#{api._have["language"]}'
    window = api._window = webview.create_window(TITLE, page, js_api=api, width=SIZE[0], height=SIZE[1],
                                                 min_size=SMALLEST, background_color="#141414")
    asked = threading.Event()

    def closing():
        if not api._work.locked() or asked.is_set():
            api._stop.set()
            return True
        asked.set()  # (the first time: the page says what it would stop)
        threading.Timer(6, asked.clear).start()
        threading.Thread(target=window.run_js, args=("closing()",), daemon=True).start()
        return False
    window.events.closing += closing
    window.events.shown += lambda: dress(window)
    port = os.environ.get("BOTW_AP_LAUNCHER_DEBUG")  # (for tests: the page can be driven through that port)
    if port:
        webview.settings["REMOTE_DEBUGGING_PORT"] = int(port)
    webview.start(gui="edgechromium")
    if not api._work.acquire(timeout=20):  # (an install that was stopped tidies up)
        os._exit(1)
    return 0


if __name__ == "__main__":
    sys.exit(install.make_files(*sys.argv[2:4]) if sys.argv[1:2] == ["--files"] else main())
