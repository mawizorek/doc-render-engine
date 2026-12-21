"""binder-nav: REPLACE the folder sidebar with the binder tree. Spec: `specs/binder-nav.md`.

🚦 GATED. Does nothing unless the site's `site.yml` says `nav_source: binders`.
Until then `bindertree.shadow()` (stage 00c) only REPORTS the sidebar this would
draw.

⚠️ LENIENT BY DEFAULT ONCE LIVE (Dexter, 2026-12-20). Dead ids, missing
binders, cycles and the old flag are REPORTED and skipped, and the build goes
on. Add `nav_strict: true` to site.yml to make them abort (N6/N9 as written).

Runs at stage 00, straight after instance.py sorts the folder tree, so every
later on_nav stage (prune, shape, seal, settle, chain) works on the binder tree
instead. Unlisted pages are skipped here AND pruned at 00b; belt and braces.

Shape:
    top level        the chain of `binder-root` (D1)
    a binder         Section(title): the binder page first, then its entries
    `section:`       Section(label) holding the entries up to the next header
    FIRST appearance the real Page object (or Section, for a binder), so active
                     state + breadcrumbs follow it. Positional only: all binders
                     a page names are equal (N1), so "first" means first in
                     sidebar order, never first in the page's own list (D2)
    later appearance Link(title, url): it shows, it never claims "you are here"
    unordered        members the chain lacks render at the end (N5)
    not public       skipped (D4)
    `nav: hidden`    on a binder page (N11): the binder keeps its own row and
                     draws none of its members. Read through navstate.declared(),
                     never parsed here. `expanded` and `routed` on a binder are
                     reported, not built yet; the binder draws as `collapsed`.

Every Page not drawn gets `parent = None`, so no breadcrumb can show a folder
path that no longer exists in the sidebar.
"""

from __future__ import annotations

from . import bindertree, navstate, state


def _id(meta) -> str:
    return str((meta or {}).get("id") or "").strip()


def _public(meta) -> bool:
    return str((meta or {}).get("status") or "").strip().lower() == "public"


def enabled() -> bool:
    return str(state.INSTANCE.get("nav_source") or "").strip().lower() == "binders"


def swap(nav_obj, files):
    """Stage 00 add-on. Returns nav_obj, replaced in place when enabled."""
    if not enabled() or nav_obj is None:
        return nav_obj
    from mkdocs.structure.nav import Link, Section

    got = bindertree.build(strict=state.INSTANCE.get("nav_strict") is True)
    tree = got["binders"]
    if bindertree.ROOT not in tree:
        state.note("missing_required", "`nav_source: binders` but no `" + bindertree.ROOT
                   + "` binder. The folder sidebar was kept.")
        return nav_obj

    by_id: dict = {}
    all_pages: list = []
    for f in files:
        page = getattr(f, "page", None)
        if page is None or not getattr(page, "is_page", False):
            continue
        all_pages.append(page)
        pid = _id(state.BY_SRC.get(getattr(f, "src_uri", ""), {}))
        if pid:
            by_id.setdefault(pid, page)

    drawn: list = []
    placed: set = set()  # id(page): identity, never Page.__eq__

    def place(page) -> bool:
        if id(page) in placed:
            return False
        placed.add(id(page))
        drawn.append(page)
        return True

    def node(cid: str, bid: str, seen: frozenset):
        page = by_id.get(cid)
        if page is None:
            return None  # hidden: never built
        meta = state.BY_SRC.get(page.file.src_uri, {})
        if not _public(meta):
            return None
        title = str(meta.get("title") or page.title or cid)
        if cid in tree and cid not in seen and place(page):
            mode = navstate.declared(page.file.src_uri)
            if mode == "hidden":
                state.note("notes", page.file.src_uri + " - binder nav hidden - its row "
                           "shows, its members are not drawn under it.")
                return page
            if mode in ("expanded", "routed"):
                state.note("notes", page.file.src_uri + ": `nav: " + mode + "` is not "
                           "built for binders yet. Drawn collapsed.")
            kids = branch(cid, seen | {cid})
            return Section(title, kids) if kids else None
        if cid not in tree and place(page):
            return page
        return Link(title, page.file.url)

    def branch(bid: str, seen: frozenset) -> list:
        entries = bindertree.ordered(tree[bid])
        out: list = []
        bpage = by_id.get(bid)
        if bid != bindertree.ROOT and bpage is not None:
            out.append(bpage)  # placed by node() when its Section was claimed
        current = None
        for e in entries:
            if "section" in e:
                current = Section(e["section"], [])
                out.append(current)
                continue
            item = node(e["id"], bid, seen)
            if item is not None:
                (current.children if current is not None else out).append(item)
        return [x for x in out if not (isinstance(x, Section) and not x.children)]

    items = branch(bindertree.ROOT, frozenset({bindertree.ROOT}))

    for page in all_pages:
        page.parent = None
    _parents(items, None, Section)

    nav_obj.items = items
    nav_obj.pages = list(drawn)
    state.note("notes", "binder-nav LIVE: sidebar drawn from `" + bindertree.ROOT + "`, "
               + str(len(drawn)) + " page(s) placed, folder tree discarded.")
    return nav_obj


def _parents(items: list, parent, section_cls) -> None:
    for item in items:
        item.parent = parent
        if isinstance(item, section_cls):
            _parents(item.children, item, section_cls)
