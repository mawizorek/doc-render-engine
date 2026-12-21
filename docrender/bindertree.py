"""binder-nav: the binder TREE. Spec: `specs/binder-nav.md` (rev 2026-12-20 22:44).

Two claimants on one fact, reconciled AT BUILD TIME (no bot, no commits):

    page side    `binder:` on every page, binders included. A list of binder
                 ids, at least one. All listed binders are EQUAL; nothing on
                 the page carries weight or order (N1).
    binder side  `chain:` on a `type: binder` page. ORDER ONLY (N3).

Membership = the chain + every page naming the binder (N4). A page that names a
binder its chain lacks is UNORDERED: it renders at the end of that binder and
the build report lists it for Michael to place (N5). A chain entry whose page
doesn't name the binder is STALE membership: it still renders where the chain
puts it, and the report flags it.

A page naming no binder and in no chain is UNFILED: built, searchable, not in the
sidebar, and counted in the report (N2).

FAILS (abort only under `nav_strict: true`, otherwise reported):
    a chain naming an id no page carries       (N6: forwarding + QR broke)
    a claim naming a binder that doesn't exist (same law, page side)
    a binder that contains itself              (N9)
    the retired flag, `binder: true|false`     (D8)

Visibility wins (D4): only `public` members draw.

This module only BUILDS the tree. bindernav.py turns it into MkDocs nav.
"""

from __future__ import annotations

from . import nav, navstate, state

ROOT = "binder-root"


def _id(meta) -> str:
    return str((meta or {}).get("id") or "").strip()


def _public(meta) -> bool:
    return str((meta or {}).get("status") or "").strip().lower() == "public"


def claims(meta) -> list:
    """The page's `binder:` ids, deduped, all equal. The retired bool flag = []."""
    val = (meta or {}).get("binder")
    if val is None or isinstance(val, bool):
        return []
    items = val if isinstance(val, list) else [val]
    out: list = []
    for item in items:
        if isinstance(item, bool) or not isinstance(item, (str, int)):
            continue
        bid = str(item).strip().lstrip("@")
        if bid and bid not in out:
            out.append(bid)
    return out


def build(strict: bool | None = None) -> dict:
    """Resolve every binder. Returns

        {"binders":  {bid: {"src", "title", "entries", "unordered", "stale"}},
         "unfiled":  [page id, ...],
         "failures": [message, ...]}

    `entries` is the chain resolved: {"section", "subtitle"} or {"id"}.
    `unordered` is the claims the chain lacks, in source order.
    `stale` is chain ids whose page doesn't name this binder.
    """
    by_id: dict = {}
    for src, meta in sorted(state.BY_SRC.items()):
        pid = _id(meta)
        if pid and pid not in by_id:
            by_id[pid] = (src, meta or {})

    failures: list = []
    tree: dict = {}
    for pid, (src, meta) in by_id.items():
        if not nav.is_binder(meta):
            continue
        raw = meta.get("chain")
        entries: list = []
        listed: list = []
        for n, item in enumerate(raw if isinstance(raw, list) else [], 1):
            if isinstance(item, dict):
                title = str(item.get("section") or "").strip()
                if title:
                    entries.append({"section": title,
                                    "subtitle": str(item.get("subtitle") or "").strip()})
                continue
            cid = str(item).strip().lstrip("@")
            if not cid:
                continue
            if cid not in by_id:
                failures.append(src + " chain entry " + str(n) + " names `" + cid
                                + "`, which is not the id of any page. An id changed, "
                                "so its forwarding and QR codes broke.")
                continue
            if cid not in listed:
                entries.append({"id": cid})
                listed.append(cid)
        tree[pid] = {"src": src, "title": str(meta.get("title") or pid),
                     "entries": entries, "listed": listed, "unordered": [], "stale": []}

    unfiled: list = []
    named: dict = {}
    for pid, (src, meta) in by_id.items():
        if isinstance(meta.get("binder"), bool):
            failures.append(src + " `binder: " + str(meta["binder"]).lower() + "` is the "
                            "RETIRED flag (binder-type.md B2). `binder:` lists binder ids "
                            "now (binder-nav.md N1).")
        want = claims(meta)
        named[pid] = set(want)
        for bid in want:
            if bid not in tree:
                failures.append(src + " names binder `" + bid + "`, which does not "
                                "exist (no `type: binder` page carries that id).")
                continue
            if bid == pid:
                failures.append(src + " names itself as its own binder.")
                continue
            if pid not in tree[bid]["listed"] and pid not in tree[bid]["unordered"]:
                tree[bid]["unordered"].append(pid)

    in_chain = set()
    for bid, b in tree.items():
        b["stale"] = [cid for cid in b["listed"] if bid not in named.get(cid, set())]
        in_chain.update(b["listed"])
    unfiled = sorted(pid for pid in by_id
                     if pid != ROOT and not named.get(pid) and pid not in in_chain)

    failures.extend(_cycles(tree))

    if strict is None:
        strict = state.INSTANCE.get("nav_strict") is True
    if failures:
        if strict:
            from mkdocs.exceptions import Abort  # only under a real build
            raise Abort("binder-nav: " + str(len(failures)) + " failure(s)\n  "
                        + "\n  ".join(failures))
        for f in failures:
            state.note("missing_required", "binder-nav (fails under `nav_strict`): " + f)

    _report(tree, unfiled)
    for b in tree.values():
        b.pop("listed", None)
    return {"binders": tree, "unfiled": unfiled, "failures": failures}


def _report(tree: dict, unfiled: list) -> None:
    """The worklist half: what Michael has to place or confirm."""
    for bid in sorted(tree):
        b = tree[bid]
        if b["unordered"]:
            state.note("notes", "binder-nav UNORDERED in `" + bid + "` (rendered at the end; "
                       "add to its chain to place): " + ", ".join(b["unordered"]))
        if b["stale"] and bid != ROOT:
            state.note("notes", "binder-nav STALE in `" + bid + "` (chain lists them, the "
                       "page doesn't name this binder): " + ", ".join(b["stale"]))
    if unfiled:
        state.note("notes", "binder-nav UNFILED: " + str(len(unfiled)) + " page(s) name no "
                   "binder and are not in the sidebar. Still built and searchable.")


def _children(tree: dict, bid: str) -> list:
    b = tree[bid]
    kids = [e["id"] for e in b["entries"] if "id" in e] + b["unordered"]
    return [k for k in kids if k in tree]


def _cycles(tree: dict) -> list:
    """Every binder loop, named once (N9)."""
    found: list = []
    seen_loops: set = set()
    done: set = set()

    def walk(bid: str, path: list) -> None:
        if bid in path:
            loop = path[path.index(bid):] + [bid]
            key = frozenset(loop)
            if key not in seen_loops:
                seen_loops.add(key)
                found.append("binder cycle: " + " -> ".join(loop) + ". A binder can't "
                             "contain itself.")
            return
        if bid in done:
            return
        for kid in _children(tree, bid):
            walk(kid, path + [bid])
        done.add(bid)

    for bid in sorted(tree):
        walk(bid, [])
    return found


def ordered(b: dict) -> list:
    """A binder's rendered entries: its chain, then its unordered members."""
    return list(b["entries"]) + [{"id": i} for i in b["unordered"]]


def drawn(tree: dict, bid: str, depth: int = 0, seen: set | None = None,
          placed: set | None = None) -> list:
    """The sidebar rows one binder would draw: (depth, kind, label).

    Same rule as bindernav: a page or binder's FIRST appearance in sidebar order
    is the real one ("page"/"binder"); every later appearance is a "link". A
    binder declaring `nav: hidden` draws its row and nothing under it.
    """
    seen = set() if seen is None else seen
    placed = set() if placed is None else placed
    if bid in seen or bid not in tree:
        return []
    seen = seen | {bid}
    rows: list = []
    for e in ordered(tree[bid]):
        if "section" in e:
            rows.append((depth, "section", e["section"]))
            continue
        cid = e["id"]
        meta = _meta_by_id(cid)
        if not _public(meta):
            continue
        title = str(meta.get("title") or cid)
        if cid in placed:
            rows.append((depth, "link", title))
            continue
        placed.add(cid)
        if cid in tree:
            rows.append((depth, "binder", title))
            if navstate.declared(tree[cid]["src"]) != "hidden":
                rows += drawn(tree, cid, depth + 1, seen, placed)
        else:
            rows.append((depth, "page", title))
    return rows


def _meta_by_id(pid: str) -> dict:
    for meta in state.BY_SRC.values():
        if _id(meta) == pid:
            return meta or {}
    return {}


def shadow() -> dict:
    """Stage 00c add-on when NOT live: report the sidebar binders would draw."""
    if not any(nav.is_binder(m) or "binder" in (m or {}) for m in state.BY_SRC.values()):
        return {}
    got = build()
    tree = got["binders"]
    if ROOT not in tree:
        state.note("notes", "binder-nav shadow: no `" + ROOT + "` binder, so there is no "
                   "top level to draw. Add one whose `chain:` lists the top binders.")
        return got
    lines = ["binder-nav shadow sidebar (from `" + ROOT + "`):"]
    for depth, kind, label in drawn(tree, ROOT):
        mark = {"section": "## ", "binder": "+ ", "page": "- ", "link": "~ "}[kind]
        lines.append("    " + "  " * depth + mark + label)
    reachable = {ROOT}
    stack = [ROOT]
    while stack:
        for kid in _children(tree, stack.pop()):
            if kid not in reachable:
                reachable.add(kid)
                stack.append(kid)
    orphans = sorted(b for b in tree if b not in reachable)
    if orphans:
        lines.append("    orphan binder(s), unreachable from root: " + ", ".join(orphans))
    state.note("notes", "\n".join(lines))
    return got
