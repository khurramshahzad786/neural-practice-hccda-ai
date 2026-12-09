"""Keep the app's imported modules in step with their source files.

Streamlit Community Cloud can pull a new commit into the running app without restarting Python. app.py is read
fresh on every run, but modules it already imported stay in memory, so new and old code get mixed (for example a
new page calling a helper that the old copy of a module does not have yet). refresh() re-imports every listed
module whose source file is newer than the code that was compiled for it.

A module that loads a data file at import time can expose DATA_STAMP (the stamp it loaded) and data_stamp() (the
file's stamp now). It is re-imported when the two differ, so a commit that only changes the data is picked up too.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import struct
import sys
from collections.abc import Iterable


def _compiled_mtime(path: str) -> int | None:
    """Source mtime recorded in the module's .pyc when it was compiled, or None when unknown."""
    try:
        with open(importlib.util.cache_from_source(path), "rb") as fh:
            head = fh.read(16)
    except (OSError, NotImplementedError, ValueError):
        return None
    if len(head) < 16 or struct.unpack("<I", head[4:8])[0] != 0:  # hash-based .pyc files carry no mtime
        return None
    return struct.unpack("<I", head[8:12])[0]


def _data_changed(mod: object) -> bool:
    """True when the module's data file changed after the module loaded it."""
    stamp = getattr(mod, "data_stamp", None)
    if not callable(stamp) or not hasattr(mod, "DATA_STAMP"):
        return False
    try:
        return stamp() != mod.DATA_STAMP
    except OSError:
        return False


def refresh(names: Iterable[str]) -> list[str]:
    """Reload stale modules, in the order given (dependencies first). Returns the names reloaded."""
    reloaded = []
    for name in names:
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None)
        if not path:
            continue
        if _data_changed(mod):
            importlib.reload(mod)
            reloaded.append(name)
            continue
        try:
            src = int(os.path.getmtime(path)) & 0xFFFFFFFF
        except OSError:
            continue
        if getattr(mod, "_np_src_mtime", None) == src:  # already checked against this version of the file
            continue
        compiled = _compiled_mtime(path)
        if compiled is not None and src != compiled:  # the file changed after this module was compiled and loaded
            importlib.reload(mod)
            reloaded.append(name)
        mod._np_src_mtime = src
    return reloaded
