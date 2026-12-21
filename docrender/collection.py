"""Stage 05b support -- `type: binder`: a COLLECTION, resolved. No MkDocs event.

Spec: `specs/binder-type.md` (2026-10-11), revised by `specs/binder-nav.md`
(2026-12-20). A program is completed in order; a binder is kept and consulted.
Same `chain:` key, opposite behaviour, so the two answers live behind two
resolvers:

    nav.declared()          reading orders (index, program): prev/next, strips
    collection.binders()    collections (binder)
    collection.expanded()   one binder resolved, for binder.py / packet.py /
                            chainlist.py

EXPANSION (B3, revised 2026-12-21 by binder-nav D6):

  * a PROGRAM id opens into [its own page, then its chain]; that page is the
    section's tab sheet (B7).
  * an `index` id stays ONE page -- expanding a hub would pull a folder in.
  * a BINDER id opens too, now. Binders nest (binder-nav N7), so printing
    Departments has to print the handbooks inside it. The nested binder becomes
    a `{section}` separator titled with its own title, then its own expansion,
    recursively. Its inner sections follow as separators of their own (a packet
    has ONE level of separators, so nesting flattens). A binder reached again
    while it is still being expanded is a CYCLE: reported, skipped.
  * pages that NAME this binder in `binder:` but are missing from its chain are
    appended at the end, the same self-heal the sidebar does (binder-nav N5).

A `{section, subtitle}` mapping passes through as a separator (B6). Repeats:
first appearance wins, later ones are noted (B4).

ITS OWN MODULE because nav.py sat at the ~22KB read ceiling, and because the
concern is different: nav.py WIRES an order, this COLLECTS a list.
"""

from __future__ import annotations

from . import nav, state


def binders(report: bool = True) -> dict:
    """{src_uri: raw chain items} for every `type: binder` with a LIST chain."""
    out: dict = {}
    for src, meta in state.BY_SRC.items():
        if not nav.is_binder(meta):
            continue
        raw = (meta or {}).get("chain")
        if raw is None:
            if report:
                state.note(
                    "missing_required",
                    src + " is `type: binder` and declares no `chain:`. A binder "
                    "IS its list, so there is nothing to collect.",
                )
            continue
        if not isinstance(raw, list):
            if report:
                state.note(
                    "missing_required",
                    src + " is `type: binder` and its `chain:` is a "
                    + type(raw).__name__ + ", not a list. IGNORED.",
                )
            continue
        out[src] = list(raw)
    return out


def _claims(meta) -> list:
    val = (meta or {}).get("binder")
    if isinstance(val, bool) or val is None:
        return []
    vals = val if isinstance(val, list) else [val]
    return [str(v).strip().lstrip("@") for v in vals
            if not isinstance(v, bool) and str(v).strip()]


def expanded(src: str, report: bool = False) -> list:
    """One binder's chain, resolved. Entries, in order:

        {"section": title, "subtitle": text}    a separator (B6)
        {"id": page id, "via": program id}      a page; `via` is "" for a page
                                                listed directly, or the program
                                                it was reached through (B3)

    `report=True` is passed by exactly ONE caller per build (binder.py) so each
    finding prints once.
    """
    all_chains = binders(report=False)
    chains = nav.declared(report=False)
    id_src: dict = {}
    for s, m in state.BY_SRC.items():
        pid = str((m or {}).get("id") or "").strip()
        if pid and pid not in id_src:
            id_src[pid] = s

    out: list = []
    seen: dict = {}

    def note(bucket, text):
        if report:
            state.note(bucket, text)

    def add(pid, via, pos):
        if pid in seen:
            note("notes", src + " binder reaches `" + pid + "` again at entry " + str(pos)
                 + (" (inside `" + via + "`)" if via else "") + "; it stays at "
                 "its first appearance, entry " + str(seen[pid]) + ".")
            return
        seen[pid] = pos
        out.append({"id": pid, "via": via})

    def items_of(bsrc: str) -> list:
        raw = list(all_chains.get(bsrc) or [])
        bid = str((state.BY_SRC.get(bsrc) or {}).get("id") or "").strip()
        listed = {str(i).strip().lstrip("@") for i in raw if not isinstance(i, dict)}
        if bid:
            for s, m in sorted(state.BY_SRC.items()):
                pid = str((m or {}).get("id") or "").strip()
                if pid and pid not in listed and bid in _claims(m):
                    raw.append(pid)  # named it, chain forgot it: end of the binder (N5)
        return raw

    def walk(bsrc: str, stack: tuple):
        for n, item in enumerate(items_of(bsrc), 1):
            if isinstance(item, dict):
                title = str(item.get("section") or "").strip()
                if not title:
                    note("missing_required", bsrc + " binder entry " + str(n)
                         + " is a mapping with no `section:` title. SKIPPED.")
                    continue
                out.append({"section": title,
                            "subtitle": str(item.get("subtitle") or "").strip()})
                continue
            pid = str(item).strip().lstrip("@")
            if not pid:
                continue
            tsrc = id_src.get(pid)
            if tsrc is None:
                note("dead_links", bsrc + " binder names `" + pid + "`, which is not "
                     "the id of any page on this site. SKIPPED.")
                continue
            tmeta = state.BY_SRC.get(tsrc, {}) or {}
            if nav.is_binder(tmeta):
                if tsrc in stack:
                    note("missing_required", src + " binder reaches `" + pid + "` inside "
                         "itself. CYCLE, SKIPPED.")
                    continue
                out.append({"section": str(tmeta.get("title") or pid).strip(),
                            "subtitle": str(tmeta.get("summary") or "").strip()})
                walk(tsrc, stack + (tsrc,))
                continue
            if nav._type(tmeta) == "program" and tsrc in chains:
                add(pid, "", n)  # the program's own page: its section's tab sheet (B7)
                for mid in chains[tsrc]:
                    add(mid, pid, n)
            else:
                add(pid, "", n)

    walk(src, (src,))
    return out
