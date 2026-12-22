"""Starts Savage Wind, in a room: for Archipelago's launcher (its button, and the links of a room's page) and the mod's
own (launcher/). The game has its own client, which joins the room savagewind.ini names as the game starts.
Plain Python, no Archipelago import."""
import os
import subprocess
from urllib.parse import unquote, urlsplit

PORT = 38281  # (a room's, when its address has none)


def program(folder: str) -> str:
    """Savage Wind's program in its folder; "" when it isn't there"""
    names = (os.path.join(folder, name) for name in ("savagewind.exe", "savagewind"))
    return next(filter(os.path.isfile, names), "")


def running(program: str) -> bool:
    """is it? (nobody may write to a program while it runs)"""
    try:
        with open(program, "r+b"):
            return False
    except OSError:
        return os.access(program, os.W_OK)  # (its read-only mark is another reason)


def _ini(folder):
    return os.path.join(folder, "savagewind.ini")


def read_settings(folder: str) -> "dict[str, str]":
    """savagewind.ini's settings; none before the game's first start"""
    try:
        with open(_ini(folder), encoding="utf8", errors="surrogateescape") as f:
            pairs = [line.split("=", 1) for line in f if "=" in line and not line.lstrip().startswith("#")]
    except FileNotFoundError:
        return {}
    return {key.strip(): value.strip() for key, value in pairs}


def write_settings(folder: str, values: "dict[str, object]") -> None:
    """these settings in savagewind.ini, every other line of it as it was"""
    left = {key: str(value) for key, value in values.items()}
    if any(not c.isprintable() for value in left.values() for c in value):  # (a link's %0A would add lines of its own)
        raise ValueError("The room's address, slot name or password has a character it can't have")
    try:
        with open(_ini(folder), encoding="utf8", errors="surrogateescape") as f:
            lines = f.read().splitlines()
    except FileNotFoundError:
        lines = []
    for i, line in enumerate(lines):
        key = line.split("=", 1)[0].strip()
        if key in left:
            lines[i] = f"{key} = {left.pop(key)}"
    lines += [f"{key} = {value}" for key, value in left.items()]
    with open(_ini(folder), "w", encoding="utf8", errors="surrogateescape", newline="\n") as f:
        f.write("".join(line + "\n" for line in lines))


def room(link: str) -> "dict[str, object]":
    """the settings that join the room of archipelago://<slot>:<password>@<host>:<port>?..."""
    url = urlsplit(link)
    if url.scheme != "archipelago" or not url.hostname:
        raise ValueError(f"{link} isn't a room's link")
    password = unquote(url.password or "")
    return {"ap_server": f"{url.hostname}:{url.port or PORT}", "ap_slot": unquote(url.username or ""),
            "ap_password": "" if password == "None" else password,  # (what the site writes for none)
            "ap_autoconnect": 1}


def play(folder: str, values: "dict[str, object] | None" = None) -> None:
    """the game, with these settings"""
    exe = program(folder)
    if not exe:
        raise FileNotFoundError(f"There is no savagewind.exe in {folder or 'the folder chosen'}")
    if running(exe):
        raise RuntimeError("Savage Wind is already running: quit it first, or choose the room in its menu "
                           "(F1, Archipelago)")
    if values:
        write_settings(folder, values)
    subprocess.Popen([exe], cwd=folder)
