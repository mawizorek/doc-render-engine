"""Extra forwarding addresses for short-code URLs. Spec: `specs/short-urls.md` S12.

`shortcode.assign` forwards the addresses a page has NOW (its folder path, its
id, a displaced code). A page that MOVED, or a page that was RETIRED into
another, also needs its OLD address to keep working: printed QR codes and
bookmarks point at it. Those addresses cannot be derived from the tree any
more, so the site lists them:

    instances/<slug>/forwards*.tsv    from <TAB> to [<TAB> why]
                                      (every matching file, name order; one
                                      file per migration keeps diffs small)

    from   an old site path, e.g. `guides/foh/` (slashes optional), or
           `@<old-id>`: the old id AND its 5-char code, computed here with
           shortcode.code_for, so a change to the code math never strands it
    to     the id of a page that is SERVED this build

Lines starting with `#` and a `from` header row are skipped. Absent file = off.

NEVER GUESSES, same as shortcode: a `to` that is not served this build is
reported and skipped, and a `from` already forwarding somewhere else keeps its
first target. A forward never overwrites a real page (write_forwards checks).
Runs only under `short_urls: true`, after shortcode.assign, in stage 02.
"""

from __future__ import annotations

from . import shortcode, state


def _rows(path):
    out = []
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = [p.strip() for p in line.split("\t")]
        if parts[0] == "from":
            continue
        if len(parts) < 2 or not parts[0] or not parts[1]:
            state.note("missing_required", path.name + " line " + str(n)
                       + ": needs `from` and `to`, tab-separated. Skipped.")
            continue
        frm = parts[0]
        if frm.startswith("@"):
            old = frm[1:].strip()
            out.append((old + "/", parts[1]))
            out.append((shortcode.code_for(old) + "/", parts[1]))
        else:
            out.append((frm.strip("/") + "/", parts[1]))
    return out


def apply(files) -> int:
    """Add the site's extra forwards to shortcode.FORWARD. Returns how many."""
    if not shortcode.enabled():
        return 0
    slug = str(state.INSTANCE.get("slug") or "").strip()
    base = state.ENGINE_ROOT / "instances" / slug
    paths = sorted(p for p in base.glob("forwards*.tsv") if p.is_file()) if slug else []
    if not paths:
        return 0
    served = {}
    for f in files.documentation_pages():
        pid = str((state.BY_SRC.get(f.src_uri) or {}).get("id") or "").strip()
        url = shortcode.URLS.get(f.src_uri)
        if pid and url:
            served[pid] = url
    added = 0
    missing = []
    for frm, to in [row for p in paths for row in _rows(p)]:
        target = served.get(to)
        if not target:
            missing.append(frm + " -> " + to)
            continue
        if frm == target:
            continue
        if frm in shortcode.FORWARD:
            if shortcode.FORWARD[frm] != target:
                state.note("notes", "forwards: `" + frm + "` already forwards to "
                           + shortcode.FORWARD[frm] + ". Kept it, skipped -> " + to + ".")
            continue
        shortcode.FORWARD[frm] = target
        added += 1
    for m in missing:
        state.note("missing_required", "forwards.tsv: " + m + " is not served this build. Not forwarded.")
    state.note("notes", "forwards: " + str(added) + " extra forwarding address(es) from forwards.tsv.")
    return added
