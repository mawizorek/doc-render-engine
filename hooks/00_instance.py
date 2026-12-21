"""Stage 00 -- load instances/<slug>/site.yml and become that site.

Then, ONLY under `nav_source: binders` in site.yml, replace the folder sidebar
with the binder tree (docrender/bindernav.py, specs/binder-nav.md). It has to
be here, before 00b, so prune/shape/seal/settle/chain all run on the tree the
reader will actually see. Off by default: the swap returns the nav untouched.

⏱️ HANG WATCHDOG (2026-12-21), CI ONLY. The `theatre` render HANGS rather than
fails (build.yml, found 2026-08-05), so no log has ever said where. After 15
minutes faulthandler prints EVERY thread's stack and exits non-zero: a silent
hang becomes a red run naming the line it was stuck on. Armed only when `CI`
is set (GitHub Actions sets it), so a local `mkdocs serve` is never killed.
Remove once theatre is fixed.
"""

import faulthandler
import os

from docrender import bindernav
from docrender.instance import on_config as _instance_config
from docrender.instance import on_nav as _sort


def on_config(config):
    if os.environ.get("CI"):
        faulthandler.dump_traceback_later(900, exit=True)
    return _instance_config(config)


def on_nav(nav, config, files):
    result = _sort(nav, config, files)
    return bindernav.swap(result if result is not None else nav, files)
