"""Stage 00 -- load instances/<slug>/site.yml and become that site.

Then, ONLY under `nav_source: binders` in site.yml, replace the folder sidebar
with the binder tree (docrender/bindernav.py, specs/binder-nav.md). It has to
be here, before 00b, so prune/shape/seal/settle/chain all run on the tree the
reader will actually see. Off by default: the swap returns the nav untouched.

⏱️ HANG WATCHDOG (2026-12-21), CI ONLY. The `theatre` render HANGS rather than
fails (build.yml, 2026-08-05): every routine run since has sat until the
15-minute job timeout and shows as CANCELLED. At 10 minutes (before that
timeout) faulthandler writes EVERY thread's stack into the run summary and
exits non-zero, so the stuck line is on the run page, not buried in a log.
Armed only when `CI` is set, so a local `mkdocs serve` is never killed.
Remove once theatre is fixed (specs/theatre-revival.md T1).
"""

import faulthandler
import os
import sys

from docrender import bindernav
from docrender.instance import on_config as _instance_config
from docrender.instance import on_nav as _sort

_DUMP = None  # kept open for the life of the build; faulthandler needs a live fd


def on_config(config):
    global _DUMP
    if os.environ.get("CI") and _DUMP is None:
        path = os.environ.get("GITHUB_STEP_SUMMARY")
        try:
            _DUMP = open(path, "a") if path else sys.stderr
        except OSError:
            _DUMP = sys.stderr
        faulthandler.dump_traceback_later(600, exit=True, file=_DUMP)
    return _instance_config(config)


def on_nav(nav, config, files):
    result = _sort(nav, config, files)
    return bindernav.swap(result if result is not None else nav, files)
