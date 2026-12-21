"""Stage 09 support: keep `unlisted` pages out of every PUBLIC directory.

Spec: `specs/binder-nav.md` section 3, step 1 (2026-12-20).

`unlisted` = live URL, absent from nav AND search (visibility.py). Three
published files still listed every one of them anyway:

    /doc-index.json   from state.PAGES   (docindex.py)
    /doc-refs.json    from state.PAGES + state.REFS
    /sitemap.xml(.gz) MkDocs writes every built page, nav or not

A public directory of every page defeats `chrome: app` one-offs: nobody has to
guess a short code when the site hands out the list.

Order, from hooks/09_index.py: `strip_pages()` BEFORE docindex runs, so the
index, the graph and the publish preview are all born clean (a filter after
the write would leave the preview listing them as "new" on every build). Then
`scrub_sitemap()` after, because MkDocs wrote the sitemap long before
on_post_build.

Cost, accepted (Dexter, 2026-12-20): a sibling site's `@peer:id` link to an
unlisted page now renders as a broken marker. Linking it from a peer is
advertising it, which is what `unlisted` refuses.

Nothing else reads state.PAGES after stage 09; it is the last post_build.
"""

from __future__ import annotations

import gzip
import re
from pathlib import Path

from . import shortcode, state

_URL = re.compile(r"[ \t]*<url>.*?</url>[ \t]*\n?", re.S)
_LOC = re.compile(r"<loc>\s*(.*?)\s*</loc>", re.S)


def _unlisted(meta) -> bool:
    return str((meta or {}).get("status") or "").strip().lower() == "unlisted"


def page_url(src: str, directory_urls: bool = True) -> str:
    """The site-relative URL MkDocs gives a source file."""
    stem = src[:-3] if src.endswith(".md") else src
    if not directory_urls:
        return stem + ".html"
    if stem == "index":
        return ""
    if stem.endswith("/index"):
        return stem[: -len("index")]
    return stem + "/"


def strip_pages() -> list:
    """Drop every unlisted id from state.PAGES and state.REFS. Returns the ids."""
    gone = []
    for meta in state.BY_SRC.values():
        if not _unlisted(meta):
            continue
        pid = str((meta or {}).get("id") or "").strip()
        if pid and pid in state.PAGES:
            state.PAGES.pop(pid, None)
            gone.append(pid)
        if pid:
            state.REFS.pop(pid, None)
    return sorted(gone)


def scrub_sitemap(config) -> int:
    """Remove unlisted pages from sitemap.xml and rewrite sitemap.xml.gz."""
    flag = _get(config, "use_directory_urls")
    directory = True if flag is None else bool(flag)
    site_dir = Path(str(_get(config, "site_dir")))
    base = str(_get(config, "site_url") or "").rstrip("/") + "/"
    # Served URL first: under `short_urls` an unlisted page lives at its code (shortcode.py).
    urls = {shortcode.URLS.get(src) or page_url(src, directory)
            for src, meta in state.BY_SRC.items() if _unlisted(meta)}
    path = site_dir / "sitemap.xml"
    if not urls or not path.exists():
        return 0

    text = path.read_text(encoding="utf-8")
    dropped = 0

    def keep(m):
        nonlocal dropped
        loc = _LOC.search(m.group(0))
        if not loc:
            return m.group(0)
        u = loc.group(1).replace("&amp;", "&")
        rel = u[len(base):] if u.startswith(base) else u.lstrip("/")
        if rel in urls:
            dropped += 1
            return ""
        return m.group(0)

    new = _URL.sub(keep, text)
    if dropped:
        path.write_text(new, encoding="utf-8")
        gz = site_dir / "sitemap.xml.gz"
        if gz.exists():
            gz.write_bytes(gzip.compress(new.encode("utf-8"), mtime=0))
    return dropped


def _get(config, key):
    if isinstance(config, dict):
        return config.get(key)
    try:
        return config[key]
    except Exception:
        return getattr(config, key, None)
