"""Keep the app's imported modules in step with their files.

Streamlit Community Cloud can pull a new commit into the running app without restarting Python. app.py is read
fresh on every run, but modules it already imported stay in memory, so new and old code (or an old question bank)
get mixed. refresh() keeps a fingerprint (modification time and size) of every listed module file and data file.
When the fingerprint differs from the one this Python process last saw, every listed module is re-imported in the
order given (dependencies first). The first call in a process also re-imports once, because a process that has been
running since before a pull cannot tell which version it imported.

The fingerprints live on the sys module, so they survive app.py reloading this module on every run.
"""

from __future__ import annotations

import importlib
import os
import sys
from collections.abc import Iterable

_SEEN = "_np_reload_fingerprints"


def _stamp(path: str) -> tuple[int, int]:
    try:
        st = os.stat(path)
    except OSError:
        return (0, 0)
    return st.st_mtime_ns, st.st_size


def fingerprint(names: Iterable[str], data_files: Iterable[str] = ()) -> tuple:
    parts = []
    for name in names:
        path = getattr(sys.modules.get(name), "__file__", None)
        if path:
            parts.append((name, _stamp(path)))
    parts += [(str(f), _stamp(str(f))) for f in data_files]
    return tuple(parts)


def refresh(names: Iterable[str], data_files: Iterable[str] = ()) -> list[str]:
    """Re-import the listed modules when any of their files (or the data files) changed. Returns the names reloaded."""
    names, data_files = list(names), [str(f) for f in data_files]
    seen = sys.__dict__.setdefault(_SEEN, {})
    key = (tuple(names), tuple(data_files))
    now = fingerprint(names, data_files)
    if seen.get(key) == now:
        return []
    reloaded = []
    for name in names:
        mod = sys.modules.get(name)
        if mod is not None and getattr(mod, "__file__", None):
            importlib.reload(mod)
            reloaded.append(name)
    seen[key] = fingerprint(names, data_files)
    return reloaded
