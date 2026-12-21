"""Stage 00 -- load instances/<slug>/site.yml and become that site.

Then, ONLY under `nav_source: binders` in site.yml, replace the folder sidebar
with the binder tree (docrender/bindernav.py, specs/binder-nav.md). It has to
be here, before 00b, so prune/shape/seal/settle/chain all run on the tree the
reader will actually see. Off by default: the swap returns the nav untouched.

⏱️ HANG WATCHDOG v3 (2026-12-21), CI ONLY. The `theatre` render hangs in the
Render step, after "Building documentation", inside C code: a Python timer
thread never got the GIL in 9 minutes, and the run summary did not carry the
faulthandler dump. So:
- on_config registers .github/hang-matcher.json, a problem matcher that turns
  every `File "...", line N in f` log line into an annotation. Annotations are
  public through the checks API; logs and summaries are login-only.
- at 10 min faulthandler (C level, works with the GIL held) writes every
  thread's stack to stderr, most recent call first, and exits non-zero.
Armed only when `CI` is set, so a local `mkdocs serve` is never killed.
Remove once theatre is fixed (specs/theatre-revival.md T1).
"""

import faulthandler
import os
import sys
from pathlib import Path

from docrender import bindernav
from docrender.instance import on_config as _instance_config
from docrender.instance import on_nav as _sort

_ARMED = False
_MATCHER = Path(__file__).resolve().parent.parent / ".github" / "hang-matcher.json"


def on_config(config):
    global _ARMED
    if os.environ.get("CI") and not _ARMED:
        _ARMED = True
        if _MATCHER.is_file():
            sys.stdout.write("::add-matcher::" + str(_MATCHER) + "\n")
            sys.stdout.flush()
        faulthandler.dump_traceback_later(600, exit=True, file=sys.stderr)
    return _instance_config(config)


def on_nav(nav, config, files):
    result = _sort(nav, config, files)
    return bindernav.swap(result if result is not None else nav, files)
