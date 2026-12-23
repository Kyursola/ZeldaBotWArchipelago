"""The world's data for the tools: worlds/botw's items, locations and logic (plain data and functions), without
Archipelago - the package's own __init__.py, which needs it, never runs.
    from world import items, locations, logic, start   (each read when it's first asked for)
"""
import importlib
import importlib.util
import json
import pathlib
import sys

WORLD = pathlib.Path(__file__).resolve().parent.parent / "worlds" / "botw"
DATA = WORLD / "data"
_PACKAGE = "botw_world"


def __getattr__(name):
    if name not in ("items", "locations", "logic", "start"):
        raise AttributeError(name)
    if _PACKAGE not in sys.modules:
        spec = importlib.util.spec_from_file_location(_PACKAGE, WORLD / "__init__.py",
                                                      submodule_search_locations=[str(WORLD)])
        sys.modules[_PACKAGE] = importlib.util.module_from_spec(spec)  # (not executed)
    return importlib.import_module(f"{_PACKAGE}.{name}")


def version():
    """the mod's version: worlds/botw/archipelago.json's, the one place it is written"""
    return json.loads((WORLD / "archipelago.json").read_text(encoding="utf8"))["world_version"]
