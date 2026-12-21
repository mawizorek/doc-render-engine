"""Stage 02 -- the publication gate. Must run before anything indexes.

Then, under `short_urls: true`, every surviving id'd page moves to its served
short code (docrender/shortcode.py). It runs HERE, after visibility has dropped
hidden pages and before MkDocs builds the nav, so every later stage sees the
final URLs. Last, the site's extra forwards (old paths of moved or retired
pages, instances/<slug>/forwards.tsv) join the forwarding map
(docrender/forwards.py).
"""

from docrender import forwards, shortcode
from docrender.visibility import on_files as _gate
from docrender.visibility import on_page_markdown  # noqa: F401


def on_files(files, config):
    result = _gate(files, config)
    files = result if result is not None else files
    shortcode.assign(files, config)
    forwards.apply(files)
    return files
