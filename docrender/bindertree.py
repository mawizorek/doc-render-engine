"""binder-nav: the binder TREE. Spec: `specs/binder-nav.md` (2026-12-20).

Two claimants on one fact, reconciled instead of ranked:

    page side    `binder:` on any page. A string or a list of binder ids. The
                 first entry is the page's HOME (N1). None declared = home is
                 `binder-unfiled` (N2).
    binder side  `chain:` on a `type: binder` page (binder-type.md B1). Owns
                 ORDER (N3).

Membership = the chain + every page claiming the binder (N4). A claim the chain
lacks is an UNSORTED member: it draws at the end of its binder, and
`bin/reconcile_binders.py` writes it into the chain under `section: Unsorted`
(N5), so the binder page stays the one true list.

FAILS (collected, raised only under `nav_source: binders`, otherwise reported
as `WILL FAIL` so the shadow run can't break a live site):
    a chain naming an id no page carries       (N6: forwarding + QR broke)
    a claim naming a binder that doesn't exist (same law, page side)
    a binder that contains itself              (N9)
    the retired flag, `binder: true|false`     (D8)

Visibility wins (D4): only `public` members draw. Hidden and unlisted pages
stay valid chain ids, so the dead-id rule never fires on a page that exists.

This module only BUILDS the tree. It never touches MkDocs nav objects; the
sidebar swap reads `build()` once the shadow diff is clean.
"""

from __future__ import annotations

from . import nav, state

ROOT = "binder-root"
UNFILED = "binder-unfiled"
UNSORTED = "Unsorted"


def _id(meta) -> str:
    return str((meta or {}).get("id") or "").strip()


def _public(meta) -> bool:
    return str((meta or {}).get("status") or "").strip().lower() == "public"


def claims(meta) -> list:
    """The page's `binder:` ids, home first, deduped. The retired bool flag = []."""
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

        {"binders": {bid: {"src", "title", "entries", "unsorted"}},
         "home":    {page id: home binder id},
         "failures": [message, ...]}

    `entries` is the chain resolved: {"section", "subtitle"} or {"id"}.
    `unsorted` is the claims the chain lacks, in source order.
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
        listed: set = set()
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
                listed.add(cid)
        tree[pid] = {"src": src, "title": str(meta.get("title") or pid),
                     "entries": entries, "listed": listed, "unsorted": []}

    listed_in: dict = {}
    for bid in sorted(tree):
        for cid in sorted(tree[bid]["listed"]):
            listed_in.setdefault(cid, bid)

    home: dict = {}
    for pid, (src, meta) in by_id.items():
        if isinstance(meta.get("binder"), bool):
            failures.append(src + " `binder: " + str(meta["binder"]).lower() + "` is the "
                            "RETIRED flag (binder-type.md B2). `binder:` names binder ids "
                            "now (binder-nav.md N1).")
        if pid in (ROOT, UNFILED):
            continue
        want = claims(meta)
        if not want:
            # Listed by a chain but no claim: the chain is the claim. Only a page
            # in no chain AND with no `binder:` falls to unfiled (N2).
            want = [listed_in[pid]] if pid in listed_in else [UNFILED]
        home[pid] = want[0]
        for bid in want:
            if bid not in tree:
                if bid == UNFILED and UNFILED not in by_id:
                    continue  # reported once below, not per page
                failures.append(src + " claims binder `" + bid + "`, which does not "
                                "exist (no `type: binder` page carries that id).")
                continue
            if bid == pid:
                failures.append(src + " claims itself as its own binder.")
                continue
            if pid not in tree[bid]["listed"] and pid not in tree[bid]["unsorted"]:
                tree[bid]["unsorted"].append(pid)

    if UNFILED not in tree and any(h == UNFILED for h in home.values()):
        state.note("missing_required", "No `" + UNFILED + "` binder exists, so pages that "
                   "declare no `binder:` have nowhere to live. Add REPO_PAGES/BINDER/"
                   + UNFILED + ".md (`type: binder`, `status: unlisted`).")

    failures.extend(_cycles(tree))

    if strict is None:
        strict = str(state.INSTANCE.get("nav_source") or "").strip() == "binders"
    if failures:
        if strict:
            from mkdocs.exceptions import Abort  # only under a real build
            raise Abort("binder-nav: " + str(len(failures)) + " failure(s)\n  "
                        + "\n  ".join(failures))
        for f in failures:
            state.note("missing_required", "WILL FAIL under `nav_source: binders`: " + f)

    for b in tree.values():
        b.pop("listed", None)
    return {"binders": tree, "home": home, "failures": failures}


def _children(tree: dict, bid: str) -> list:
    b = tree[bid]
    kids = [e["id"] for e in b["entries"] if "id" in e] + b["unsorted"]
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


def drawn(tree: dict, bid: str, depth: int = 0, seen: set | None = None) -> list:
    """The sidebar rows one binder would draw: (depth, kind, label). D4 applied."""
    seen = set() if seen is None else seen
    if bid in seen or bid not in tree:
        return []
    seen = seen | {bid}
    rows: list = []
    b = tree[bid]
    entries = list(b["entries"])
    if b["unsorted"]:
        entries.append({"section": UNSORTED, "subtitle": ""})
        entries += [{"id": i} for i in b["unsorted"]]
    for e in entries:
        if "section" in e:
            rows.append((depth, "section", e["section"]))
            continue
        cid = e["id"]
        meta = _meta_by_id(cid)
        if not _public(meta):
            continue
        title = str(meta.get("title") or cid)
        if cid in tree:
            rows.append((depth, "binder", title))
            rows += drawn(tree, cid, depth + 1, seen)
        else:
            rows.append((depth, "page", title))
    return rows


def _meta_by_id(pid: str) -> dict:
    for meta in state.BY_SRC.values():
        if _id(meta) == pid:
            return meta or {}
    return {}


def shadow() -> dict:
    """Stage 00c add-on: build the tree and REPORT the sidebar it would draw.

    Shadow mode (binder-nav.md section 3, step 3). The folder sidebar keeps
    serving; this just prints what binders would show, so the two can be
    compared before `nav_source: binders` flips.
    """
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
        mark = {"section": "## ", "binder": "+ ", "page": "- "}[kind]
        lines.append("    " + "  " * depth + mark + label)
    reachable = {ROOT}
    stack = [ROOT]
    while stack:
        for kid in _children(tree, stack.pop()):
            if kid not in reachable:
                reachable.add(kid)
                stack.append(kid)
    orphans = sorted(b for b in tree if b not in reachable and b != UNFILED)
    if orphans:
        lines.append("    orphan binder(s), unreachable from root: " + ", ".join(orphans))
    pending = sum(len(b["unsorted"]) for b in tree.values())
    if pending:
        lines.append("    " + str(pending) + " claim(s) waiting for the reconcile bot.")
    state.note("notes", "\n".join(lines))
    return got
