"""Short-code URLs. Spec: `specs/short-urls.md`. Rulings: Michael, 2026-12-20/21.

🚦 GATED. Does nothing unless the site's `site.yml` says `short_urls: true`.

Every page with an `id:` is SERVED at a short code at the site root:

    xt_id:   optional frontmatter. If it is set, valid and unique, it IS the
             code. Meant to mirror an external record id (a FileMaker key, a
             ClickUp task id) so a page and its database row share a handle.
             No history is kept for it: change it and the previous xt URL dies.
    default  5 characters computed from the `id`: the first 48 bits of
             sha256, base-31, alphabet without lookalikes (no 0 1 i l o).
             Same id = same code, forever. CONTRACT for outside readers
             (FileMaker): specs/short-urls.md section C.

Every ALTERNATE address keeps working and forwards to the served one, written
as small redirect pages after the build (stage 09):

    the folder path   where the file sits now, e.g. REPO_PAGES/doc-x/
    the id            <id>/
    the 5-char code   only when an xt_id took the served slot

So printed QR codes, bookmarks and hand-typed paths keep working.

COLLISIONS NEVER GUESS. A served code that clashes with another page's served
code, forwarding path or a top-level folder keeps its folder URL for this build
and is reported (missing_required). Fix it with an `xt_id:` pin.

NOT CHANGED: the site home page stays at the root; pages without an `id:` keep
their folder URL and are counted. Sites with `use_directory_urls: false` are
skipped (reported).

⚠️ QR CODES encode the SERVED url. A page that prints a QR from its xt_id url
loses it if the xt_id is ever removed. Pin the xt_id before printing.
"""

from __future__ import annotations

import hashlib
import html
import os
import posixpath
import re

from . import state

ALPHABET = "23456789abcdefghjkmnpqrstuvwxyz"  # 31 symbols, no 0 1 i l o
LENGTH = 5
_XT = re.compile(r"^[a-z0-9][a-z0-9_-]{2,31}$")
_ID_PATH = re.compile(r"^[A-Za-z0-9._-]+$")

#: src_uri -> served url ("k7m2q/"). Reset every build by assign().
URLS: dict = {}
#: forwarding path ("REPO_PAGES/doc-x/") -> served url. Reset every build.
FORWARD: dict = {}


def enabled() -> bool:
    return state.INSTANCE.get("short_urls") is True


def code_for(page_id: str) -> str:
    """The 5-char code for an id. Pure function: same id, same code."""
    # First 6 bytes only (48 bits): exact in FileMaker's 15-digit numbers and in
    # JavaScript doubles, so any reader can recompute a code without bignums.
    # 31**5 is about 2**24.8, so 48 bits loses nothing. CONTRACT: specs/short-urls.md.
    n = int.from_bytes(hashlib.sha256(page_id.encode("utf-8")).digest()[:6], "big")
    out = []
    for _ in range(LENGTH):
        n, r = divmod(n, len(ALPHABET))
        out.append(ALPHABET[r])
    return "".join(out)


def folder_url(src: str) -> str:
    stem = src[:-3] if src.endswith(".md") else src
    if stem == "index" or stem.lower() == "readme":
        return ""
    if stem.endswith("/index") or stem.lower().endswith("/readme"):
        return stem.rsplit("/", 1)[0] + "/"
    return stem + "/"


def _xt(meta) -> str:
    raw = (meta or {}).get("xt_id")
    if raw is None or isinstance(raw, bool):
        return ""
    return str(raw).strip().lower()


def _set_dest(f, url: str, site_dir: str) -> None:
    dest = url + "index.html"
    f.dest_uri = dest
    f.url = url
    try:
        f.abs_dest_path = os.path.normpath(os.path.join(site_dir, dest))
    except AttributeError:
        pass  # derived property on this MkDocs version


def assign(files, config) -> None:
    """Stage 02 add-on (on_files): move every id'd page to its served code."""
    URLS.clear()
    FORWARD.clear()
    if not enabled():
        return
    if _get(config, "use_directory_urls") is False:
        state.note("missing_required", "`short_urls: true` needs `use_directory_urls`. Skipped.")
        return

    pages = []
    for f in files.documentation_pages():
        meta = state.BY_SRC.get(f.src_uri) or {}
        pid = str(meta.get("id") or "").strip()
        pages.append((f, meta, pid))

    top = {f.src_uri.split("/", 1)[0] for f in files if "/" in f.src_uri}
    auto = {pid: code_for(pid) for _, _, pid in pages if pid}

    want: dict = {}      # src -> served code
    noid = 0
    for f, meta, pid in pages:
        if folder_url(f.src_uri) == "":
            continue  # site home stays at the root
        if not pid:
            noid += 1
            continue
        xt = _xt(meta)
        if xt and not _XT.match(xt):
            state.note("missing_required", f.src_uri + ": `xt_id: " + xt + "` is not URL-safe "
                       "(lowercase letters, digits, - or _, 3 to 32 long). Using the id's code.")
            xt = ""
        want[f.src_uri] = xt or auto[pid]

    counts: dict = {}
    for code in want.values():
        counts[code] = counts.get(code, 0) + 1
    taken_by_other = set(auto.values()) | {pid for _, _, pid in pages if pid}

    site_dir = str(_get(config, "site_dir") or "")
    moved = 0
    for f, meta, pid in pages:
        code = want.get(f.src_uri)
        if not code:
            continue
        clash = ""
        if counts[code] > 1:
            clash = "another page is served at it too"
        elif code in top:
            clash = "a top-level folder has that name"
        elif code != auto.get(pid) and code in taken_by_other - {pid, auto.get(pid)}:
            clash = "it is another page's id or 5-char code"
        if clash:
            state.note("missing_required", f.src_uri + ": short code `" + code + "` is refused ("
                       + clash + "). Kept at its folder URL. Pin a different `xt_id:`.")
            continue
        served = code + "/"
        old = folder_url(f.src_uri)
        _set_dest(f, served, site_dir)
        URLS[f.src_uri] = served
        moved += 1
        for path in (old, pid + "/" if _ID_PATH.match(pid) else "",
                     auto[pid] + "/" if code != auto[pid] else ""):
            if not path or path == served:
                continue
            if path in FORWARD and FORWARD[path] != served:
                state.note("notes", "short-urls: `" + path + "` would forward to two pages. "
                           "Kept the first (" + FORWARD[path] + ").")
                continue
            FORWARD[path] = served

    state.note("notes", "short-urls: " + str(moved) + " page(s) served at short codes, "
               + str(len(FORWARD)) + " forwarding address(es), " + str(noid)
               + " page(s) without an id kept their folder URL.")


def _stub(target_rel: str, canonical: str) -> str:
    t = html.escape(target_rel, quote=True)
    c = html.escape(canonical, quote=True)
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"robots\" content=\"noindex\">"
            "<link rel=\"canonical\" href=\"" + c + "\">"
            "<meta http-equiv=\"refresh\" content=\"0; url=" + t + "\">"
            "<script>location.replace(\"" + t + "\"+location.search+location.hash)</script>"
            "<title>Opening…</title></head><body><a href=\"" + t + "\">Open this page.</a>"
            "</body></html>\n")


def write_forwards(config) -> int:
    """Stage 09 add-on (on_post_build): write a redirect page at every alternate address."""
    if not FORWARD:
        return 0
    site_dir = str(_get(config, "site_dir") or "")
    base = str(_get(config, "site_url") or "").rstrip("/") + "/"
    written = 0
    for path, served in sorted(FORWARD.items()):
        dest = os.path.join(site_dir, path, "index.html")
        if os.path.exists(dest):
            state.note("notes", "short-urls: forwarding `" + path + "` skipped, a real page "
                       "is built there.")
            continue
        depth = path.rstrip("/").count("/") + 1
        rel = "../" * depth + served
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "w", encoding="utf-8") as fh:
            fh.write(_stub(rel, base + served))
        written += 1
    return written


def _get(config, key):
    if isinstance(config, dict):
        return config.get(key)
    return getattr(config, key, None) if not hasattr(config, "get") else config.get(key)
