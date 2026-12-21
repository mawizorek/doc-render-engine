"""Stage 00 -- load instances/<slug>/site.yml and become that site.

Then, ONLY under `nav_source: binders` in site.yml, replace the folder sidebar
with the binder tree (docrender/bindernav.py, specs/binder-nav.md). It has to
be here, before 00b, so prune/shape/seal/settle/chain all run on the tree the
reader will actually see. Off by default: the swap returns the nav untouched.

The 2026-12-21 hang watchdog that lived here is gone: it found the theatre
hang (docrender/util.py `_PROTECTED`, exponential backtracking on an unclosed
backtick) and did its job. If a render ever hangs again, the recipe was
faulthandler.dump_traceback_later to stderr plus a problem matcher, because
annotations are public and logs are not. See commit 770dda0.
"""

from docrender import bindernav
from docrender.instance import on_config as _instance_config
from docrender.instance import on_nav as _sort


def on_config(config):
    return _instance_config(config)


def on_nav(nav, config, files):
    result = _sort(nav, config, files)
    return bindernav.swap(result if result is not None else nav, files)
