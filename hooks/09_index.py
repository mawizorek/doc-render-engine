"""Stage 09 -- publish /doc-index.json, the cross-site contract.

`unlisted` pages leave state.PAGES and state.REFS FIRST, so the index, the
reference graph and the publish preview never list them; the sitemap is
scrubbed after. See docrender/unlistedout.py (specs/binder-nav.md section 3).

Git `created`/`updated` dates are stamped onto each page entry before the
write, for the newest-pages feed. See docrender/pagedates.py.
"""

from docrender import docindex, pagedates, unlistedout


def on_post_build(config):
    unlistedout.strip_pages()
    pagedates.stamp_pages()
    docindex.on_post_build(config)
    unlistedout.scrub_sitemap(config)
