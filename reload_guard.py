"""Keep the app's imported modules in step with their source files.

Streamlit Community Cloud can pull a new commit into the running app without restarting Python. app.py is read
fresh on every run, but modules it already imported stay in memory, so new and old code get mixed (for example a
new page calling a helper that the old copy of a module does not have yet). refresh() re-imports every listed
module whose source file is newer than the code that was compiled for it.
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


def refresh(names: Iterable[str]) -> list[str]:
    """Reload stale modules, in the order given (dependencies first). Returns the names reloaded."""
    reloaded = []
    for name in names:
        mod = sys.modules.get(name)
        path = getattr(mod, "__file__", None)
        if not path:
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
