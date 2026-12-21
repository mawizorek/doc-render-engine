"""Stage 00c -- rewire prev/next after stage 00 reordered the nav.

MUST come after `00_instance.py` in mkdocs.yml. MkDocs runs same-named events
in the order the hooks are listed, and this one reads the tree that one sorts.

Then the binder-nav SHADOW: build the binder tree and report the sidebar it
would draw, without touching the real one (specs/binder-nav.md section 3, step
3). Skipped once the site is LIVE on binders (`nav_source: binders`): the swap
at stage 00 already built and reported the same tree, and building it twice
would print every finding twice.
"""

from docrender import bindernav, bindertree
from docrender.nav import on_nav as _chain


def on_nav(nav, config, files):
    result = _chain(nav, config, files)
    if not bindernav.enabled():
        bindertree.shadow()
    return result
