"""
fresh_code.py
-------------
The host pulls new code without restarting the server. app.py is read again on every
visit, but the modules it imports stay in memory, so new and old code get mixed and the
app stops with an ImportError. This forgets our own modules whenever a file has changed.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
STAMP = "_candor_code_stamp"


def stamp(folder: str = HERE) -> tuple:
    return tuple(sorted((e.name, e.stat().st_mtime_ns, e.stat().st_size)
                        for e in os.scandir(folder) if e.name.endswith(".py")))


def drop_old_modules(folder: str = HERE) -> list:
    """Forget this folder's modules if the code changed since they were loaded."""
    now = stamp(folder)
    if getattr(sys, STAMP, None) == now:
        return []
    gone = [name for name, m in list(sys.modules.items())
            if name not in ("__main__", "fresh_code")
            and os.path.dirname(os.path.abspath(getattr(m, "__file__", None) or "/-/-")) == folder]
    for name in gone:
        sys.modules.pop(name, None)
    setattr(sys, STAMP, now)
    return gone
