"""Stage 00c -- rewire prev/next after stage 00 reordered the nav.

MUST come after `00_instance.py` in mkdocs.yml. MkDocs runs same-named events
in the order the hooks are listed, and this one reads the tree that one sorts.

Then the binder-nav SHADOW: build the binder tree and report the sidebar it
would draw, without touching the real one (specs/binder-nav.md section 3, step
3). Reads only state.BY_SRC, so its position after the prune/seal stages is
tidy, not load-bearing.
"""

from docrender import bindertree
from docrender.nav import on_nav as _chain


def on_nav(nav, config, files):
    result = _chain(nav, config, files)
    bindertree.shadow()
    return result
