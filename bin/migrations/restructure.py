#!/usr/bin/env python3
"""One-shot (2026-12-21, second nav pass): sub-binders + roles out of departments.
Michael: "the binder cap was a soft first de-slop gate. we can lift it now. build it".
Map: bin/migrations/2026-12-21-restructure.json. Ops, in this order:

    new_binders   [{id, text}] a binder page written to REPO_PAGES/BINDERS/<id>.md,
                  only if no page carries that id yet.
    set_fields    id -> {key: value}: a top-level frontmatter scalar replaced, or
                  added after `id:`. Values are written exactly as given.
    rebind        [{ids, drop, add}]: on each page's `binder:` inline list, the
                  `drop` binders removed and the `add` binders appended.
    chains        binder id -> the whole new `chain:`. "§Title" = section
                  header, "-id" = deliberately removed (never re-appended),
                  else an id. Any old id neither kept nor removed is appended at
                  the end and reported, never dropped. Commented rows are kept.

Everything is skipped and reported rather than guessed. Idempotent: a rerun
changes nothing. stdout is the commit message.
"""
import json
import re
import sys
from pathlib import Path

ID_RE = re.compile(r"""^id:\s*["']?([^"'#\s]+)["']?\s*(#.*)?$""")


def split_fm(raw):
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    if not lines or lines[0].lstrip("\ufeff").strip() != "---":
        return nl, lines, None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    return nl, lines, end


def read(p):
    return p.read_bytes().decode("utf-8")


def write(p, nl, lines):
    p.write_bytes(nl.join(lines).encode("utf-8"))


def page_id(lines, end):
    for i in range(1, end):
        m = ID_RE.match(lines[i])
        if m:
            return i, m.group(1)
    return None, None


def index(root):
    ids, bad = {}, []
    for p in sorted(root.rglob("*.md")):
        if ".git" in p.parts:
            continue
        try:
            nl, lines, end = split_fm(read(p))
        except Exception:
            bad.append(str(p.relative_to(root)))
            continue
        if end is None:
            continue
        _, pid = page_id(lines, end)
        if pid:
            ids.setdefault(pid, []).append(p)
    return ids, bad


def chain_span(lines, end):
    c = next((i for i in range(1, end) if lines[i].rstrip() == "chain:"
              or re.match(r"^chain:\s*\[\s*\]\s*$", lines[i])), None)
    if c is None:
        return None, None
    j = c + 1
    while j < end and (lines[j].startswith((" ", "\t")) or not lines[j].strip()):
        j += 1
    return c, j


def fm_of(p):
    nl, lines, end = split_fm(read(p))
    return nl, lines, end


def main(spec_path, root):
    root = Path(root)
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    skipped = []
    ids, bad = index(root)
    skipped += ["unreadable: " + b for b in bad]

    def one(pid, what):
        got = ids.get(pid, [])
        if len(got) != 1:
            skipped.append(what + " " + pid + ": " + str(len(got)) + " pages carry it")
            return None
        return got[0]

    # 1. new binders
    made = 0
    for nb in spec.get("new_binders", []):
        if nb["id"] in ids:
            continue
        p = root / "REPO_PAGES" / "BINDERS" / (nb["id"] + ".md")
        if p.exists():
            skipped.append("new binder " + nb["id"] + ": " + p.name + " exists with another id")
            continue
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(nb["text"].encode("utf-8"))
        made += 1
    ids, _ = index(root)

    # 2. set fields
    fields = 0
    for pid, kv in spec.get("set_fields", {}).items():
        p = one(pid, "set_fields")
        if p is None:
            continue
        nl, lines, end = fm_of(p)
        changed = False
        for key, val in kv.items():
            want = key + ": " + val
            k = next((i for i in range(1, end) if re.match("^" + re.escape(key) + r":(\s|$)", lines[i])), None)
            if k is None:
                i, _ = page_id(lines, end)
                lines.insert(i + 1, want)
                end += 1
                changed = True
            elif lines[k] != want:
                lines[k] = want
                changed = True
        if changed:
            write(p, nl, lines)
            fields += 1

    # 3. rebind
    rebound = 0
    for grp in spec.get("rebind", []):
        drop, add = grp.get("drop", []), grp.get("add", [])
        for pid in grp["ids"]:
            p = one(pid, "rebind")
            if p is None:
                continue
            nl, lines, end = fm_of(p)
            k = next((i for i in range(1, end) if lines[i].startswith("binder:")), None)
            have = []
            if k is not None:
                val = lines[k][len("binder:"):].strip()
                if not (val.startswith("[") and val.endswith("]")):
                    skipped.append("rebind " + pid + ": `binder:` is not an inline list")
                    continue
                have = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
            new = [b for b in have if b not in drop] + [b for b in add if b not in have]
            if new == have:
                continue
            line = "binder: [" + ", ".join(new) + "]"
            if k is None:
                i, _ = page_id(lines, end)
                lines.insert(i + 1, line)
            else:
                lines[k] = line
            write(p, nl, lines)
            rebound += 1

    # 4. chains
    chained = 0
    for bid, items in spec.get("chains", {}).items():
        p = one(bid, "chain")
        if p is None:
            continue
        nl, lines, end = fm_of(p)
        c, j = chain_span(lines, end)
        old_ids, indent, comments = [], "  ", []
        if c is not None:
            for l in lines[c + 1:j]:
                m = re.match(r"^(\s+)-\s+(\S+)\s*$", l)
                if m:
                    indent = m.group(1)
                    old_ids.append(m.group(2))
                elif l.strip().startswith("#"):
                    comments.append(l)
        removed = {it[1:] for it in items if it.startswith("-")}
        rows, have = [], set()
        for it in items:
            if it.startswith("-"):
                continue
            if it.startswith("\u00a7"):
                rows.append(indent + '- section: "' + it[1:].replace('"', "'") + '"')
                continue
            if it not in ids:
                skipped.append("chain " + bid + ": `" + it + "` is no page's id, dropped")
                continue
            if it in have:
                continue
            have.add(it)
            rows.append(indent + "- " + it)
        for oid in old_ids:
            if oid not in have and oid not in removed and oid in ids:
                rows.append(indent + "- " + oid)
                have.add(oid)
                skipped.append("chain " + bid + ": `" + oid + "` was in the old chain, not the new; appended at the end")
        block = ["chain:"] + rows + comments
        new_lines = (lines[:c] + block + lines[j:]) if c is not None else (lines[:end] + block + lines[end:])
        if new_lines != lines:
            write(p, nl, new_lines)
            chained += 1

    out = ["nav: sub-binders + roles out of departments (engine migration 2026-12-21)", "",
           "binders made " + str(made) + " \u00b7 fields set " + str(fields) + " \u00b7 pages rebound "
           + str(rebound) + " \u00b7 chains rewritten " + str(chained) + " \u00b7 skipped " + str(len(skipped))]
    if skipped:
        out += ["", "skipped / reported:"] + ["- " + s for s in skipped]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
