"""Stage 00 -- load instances/<slug>/site.yml and become that site.

Then, ONLY under `nav_source: binders` in site.yml, replace the folder sidebar
with the binder tree (docrender/bindernav.py, specs/binder-nav.md). It has to
be here, before 00b, so prune/shape/seal/settle/chain all run on the tree the
reader will actually see. Off by default: the swap returns the nav untouched.

⏱️ HANG WATCHDOG (2026-12-21), CI ONLY. The `theatre` render hangs in the
Render step. Two layers:
- 9 min: a Python timer thread posts the main thread's stack as an `::error`
  workflow annotation. Annotations are public through the checks API; the run
  summary and logs are login-only. Runs only if the hang releases the GIL.
- 10 min: faulthandler (C level, works even if the GIL is held) writes every
  thread's stack into the run summary and exits non-zero.
Armed only when `CI` is set, so a local `mkdocs serve` is never killed.
Remove once theatre is fixed (specs/theatre-revival.md T1).
"""

import faulthandler
import os
import sys
import threading
import traceback

from docrender import bindernav
from docrender.instance import on_config as _instance_config
from docrender.instance import on_nav as _sort

_DUMP = None  # kept open for the life of the build; faulthandler needs a live fd
_MAIN = threading.main_thread().ident


def _annotate():
    frame = sys._current_frames().get(_MAIN)
    if frame is None:
        return
    text = "".join(traceback.format_stack(frame)[-12:])[-3500:]
    text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    sys.stdout.write("\n::error title=render hang (9 min)::" + text + "\n")
    sys.stdout.flush()


def on_config(config):
    global _DUMP
    if os.environ.get("CI") and _DUMP is None:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        try:
            _DUMP = open(path, "a") if path else sys.stderr
        except OSError:
            _DUMP = sys.stderr
        faulthandler.dump_traceback_later(600, exit=True, file=_DUMP)
        timer = threading.Timer(540, _annotate)
        timer.daemon = True
        timer.start()
    return _instance_config(config)


def on_nav(nav, config, files):
    result = _sort(nav, config, files)
    return bindernav.swap(result if result is not None else nav, files)
