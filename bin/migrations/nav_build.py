#!/usr/bin/env python3
"""One-shot (2026-12-21): the uritp-docs nav build Michael approved after the flatten.
Map: bin/migrations/2026-12-21-nav-build.json.

    renames          old id -> new id. The page's `id:` line changes and the file
                     is renamed to <new>.md beside it. Every `@old` reference and
                     every chain row `- old` in the repo follows. Old addresses
                     forward via instances/uritp/forwards*.tsv (`@old` rows).
    ref_fixes        old -> new for REFERENCES only (the old id has no page).
    unlist_if_blank  `status: public` -> `unlisted`, ONLY if the body below the
                     frontmatter holds nothing but headings. Otherwise skipped.
    retitle          id -> new `title:`.
    add_binder       binder id -> `binder:` list, added if the page has none.
    chains           binder id -> the whole new `chain:`. "§Title" = section
                     header, else an id. Every id the old chain held must be in
                     the new one: a missing one is appended at the end and
                     reported, never dropped. An id no page carries is dropped
                     and reported. Commented-out rows are kept, at the end.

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


def main(spec_path, root):
    root = Path(root)
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    out, skipped = [], []
    ids, bad = index(root)
    skipped += ["unreadable: " + b for b in bad]

    # 1. renames
    renamed = 0
    for old, new in spec.get("renames", {}).items():
        if new in ids and old not in ids:
            continue  # already done
        if old not in ids or len(ids[old]) != 1:
            skipped.append("rename " + old + ": " + str(len(ids.get(old, []))) + " pages carry it")
            continue
        if new in ids:
            skipped.append("rename " + old + ": " + new + " already taken")
            continue
        p = ids[old][0]
        nl, lines, end = split_fm(read(p))
        i, _ = page_id(lines, end)
        lines[i] = "id: " + new
        dst = p.with_name(new + ".md")
        if dst.exists():
            write(p, nl, lines)
            skipped.append("rename " + old + ": file " + dst.name + " exists, id changed, file kept")
        else:
            write(dst, nl, lines)
            p.unlink()
        ids[new] = [dst] if dst.exists() else [p]
        ids.pop(old, None)
        renamed += 1

    # 2. references
    swaps = dict(spec.get("ref_fixes", {}), **spec.get("renames", {}))
    refs = 0
    pats = [(re.compile(r"@" + re.escape(o) + r"(?![A-Za-z0-9_-])"), "@" + n,
             re.compile(r"^(\s+-\s+)" + re.escape(o) + r"(\s*)$"), n) for o, n in swaps.items()]
    for p in sorted(root.rglob("*.md")):
        if ".git" in p.parts:
            continue
        try:
            raw = read(p)
        except Exception:
            continue
        nl = "\r\n" if "\r\n" in raw else "\n"
        lines = raw.split(nl)
        changed = 0
        for k, line in enumerate(lines):
            new_line = line
            for at, at_new, row, row_new in pats:
                new_line = at.sub(at_new, new_line)
                new_line = row.sub(lambda m, rn=row_new: m.group(1) + rn + m.group(2), new_line)
            if new_line != line:
                lines[k] = new_line
                changed += 1
        if changed:
            write(p, nl, lines)
            refs += changed

    ids, _ = index(root)

    def one(pid, what):
        got = ids.get(pid, [])
        if len(got) != 1:
            skipped.append(what + " " + pid + ": " + str(len(got)) + " pages carry it")
            return None
        return got[0]

    # 3. unlist blanks
    unlisted = 0
    for pid in spec.get("unlist_if_blank", []):
        p = one(pid, "unlist")
        if p is None:
            continue
        nl, lines, end = split_fm(read(p))
        body = [l for l in lines[end + 1:] if l.strip() and not l.lstrip().startswith("#")]
        if body:
            skipped.append("unlist " + pid + ": body has content, left public")
            continue
        k = next((i for i in range(1, end) if re.match(r"^status:\s*", lines[i])), None)
        if k is None:
            skipped.append("unlist " + pid + ": no status line")
            continue
        if re.match(r"^status:\s*[\"']?unlisted", lines[k]):
            continue
        lines[k] = "status: unlisted"
        write(p, nl, lines)
        unlisted += 1

    # 4. retitle
    retitled = 0
    for pid, title in spec.get("retitle", {}).items():
        p = one(pid, "retitle")
        if p is None:
            continue
        nl, lines, end = split_fm(read(p))
        k = next((i for i in range(1, end) if lines[i].startswith("title:")), None)
        want = 'title: "' + title.replace('"', "'") + '"'
        if k is None:
            skipped.append("retitle " + pid + ": no title line")
        elif lines[k] != want:
            lines[k] = want
            write(p, nl, lines)
            retitled += 1

    # 5. add binder
    for pid, binders in spec.get("add_binder", {}).items():
        p = one(pid, "add_binder")
        if p is None:
            continue
        nl, lines, end = split_fm(read(p))
        if any(lines[i].startswith("binder:") for i in range(1, end)):
            continue
        i, _ = page_id(lines, end)
        lines.insert(i + 1, "binder: [" + ", ".join(binders) + "]")
        write(p, nl, lines)

    # 6. chains
    chained = 0
    for bid, items in spec.get("chains", {}).items():
        p = one(bid, "chain")
        if p is None:
            continue
        nl, lines, end = split_fm(read(p))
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
        rows, have = [], set()
        for it in items:
            if it.startswith("§"):
                rows.append(indent + '- section: "' + it[1:].replace('"', "'") + '"')
                continue
            cid = it
            if cid not in ids:
                skipped.append("chain " + bid + ": `" + cid + "` is no page's id, dropped")
                continue
            if cid in have:
                continue
            have.add(cid)
            rows.append(indent + "- " + cid)
        for oid in old_ids:
            if oid not in have and oid in ids:
                rows.append(indent + "- " + oid)
                have.add(oid)
                skipped.append("chain " + bid + ": `" + oid + "` was in the old chain, not the new; appended at the end")
        block = ["chain:"] + rows + comments  # commented-out rows kept, at the end
        new_lines = (lines[:c] + block + lines[j:]) if c is not None else (lines[:end] + block + lines[end:])
        if new_lines != lines:
            write(p, nl, new_lines)
            chained += 1

    out = ["nav: sectioned chains + cleanup (engine migration 2026-12-21)", "",
           "renamed " + str(renamed) + " · references fixed " + str(refs) + " · unlisted " + str(unlisted)
           + " · retitled " + str(retitled) + " · chains rewritten " + str(chained)
           + " · skipped " + str(len(skipped))]
    if skipped:
        out += ["", "skipped / reported:"] + ["- " + s for s in skipped]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
