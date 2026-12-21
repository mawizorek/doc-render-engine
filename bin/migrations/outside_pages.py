#!/usr/bin/env python3
"""One-shot migration (2026-12-21): flatten the uritp-docs pages that live
outside REPO_PAGES into REPO_PAGES, stamp `binder: [..]`, append each moved id
to its binders' `chain:`, and delete the retired pages. Map: TSV with columns
action, path, id, new_path, binder, fix.

    move     path -> new_path. Frontmatter id must equal `id` (after `fix`),
             else the row is SKIPPED, never guessed. Inserts `binder:` after
             `id:` (or merges an inline list). Body bytes are untouched.
    retire   path is deleted.
    fix      add-frontmatter      file has none: a minimal block is added
             rename-id:<old>      id line <old> becomes `id`

Then every binder named in a moved row gets the row's id appended to its
`chain:` (map order), unless it is already there. Idempotent: a rerun finds
everything moved/retired/chained and changes nothing. A file that can't be
read (not UTF-8, say) is skipped and reported, never half-written.

stdout is the commit message, so the report lives in git history.
"""
import csv
import re
import sys
from pathlib import Path

ID_RE = re.compile(r"""^id:\s*["']?([^"'#\s]+)["']?\s*(#.*)?$""")
BINDER_RE = re.compile(r"^binder:\s*(.*)$")
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.M)


def split_fm(raw):
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(nl)
    if lines[0].lstrip("\ufeff").strip() != "---":
        return nl, lines, None
    end = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    return nl, lines, end


def stamp(raw, want_id, binders, fix):
    """Return (new_text, error)."""
    if fix == "add-frontmatter" and not raw.lstrip("\ufeff").startswith("---"):
        m = TITLE_RE.search(raw)
        title = (m.group(1) if m else want_id).replace('"', "'")
        raw = "---\nid: " + want_id + '\ntitle: "' + title + '"\ntype: page\nstatus: public\n---\n\n' + raw
    nl, lines, end = split_fm(raw)
    if end is None:
        return None, "no frontmatter"
    id_idx = got = b_idx = None
    for i in range(1, end):
        m = ID_RE.match(lines[i])
        if m and id_idx is None:
            id_idx, got = i, m.group(1)
        if b_idx is None and BINDER_RE.match(lines[i]):
            b_idx = i
    if id_idx is None:
        return None, "no id line"
    if fix.startswith("rename-id:") and got == fix.split(":", 1)[1]:
        lines[id_idx] = "id: " + want_id
        got = want_id
    if got != want_id:
        return None, "id is " + got + ", map says " + want_id
    if b_idx is not None:
        val = BINDER_RE.match(lines[b_idx]).group(1).strip()
        if not (val.startswith("[") and val.endswith("]")):
            return None, "existing binder: is not an inline list"
        have = [x.strip().strip("\"'") for x in val[1:-1].split(",") if x.strip()]
        lines[b_idx] = "binder: [" + ", ".join(have + [b for b in binders if b not in have]) + "]"
    else:
        lines.insert(id_idx + 1, "binder: [" + ", ".join(binders) + "]")
    return nl.join(lines), None


def chain_append(path, ids):
    raw = path.read_bytes().decode("utf-8")
    nl, lines, end = split_fm(raw)
    if end is None:
        return None, "no frontmatter"
    c = next((i for i in range(1, end) if lines[i].rstrip() == "chain:"), None)
    if c is None:
        return None, "no block `chain:`"
    last, have, indent = c, set(), "    "
    for i in range(c + 1, end):
        m = re.match(r"^(\s+)-\s+(\S+)\s*$", lines[i])
        if not m:
            break
        indent, last = m.group(1), i
        have.add(m.group(2))
    new = [x for x in ids if x not in have]
    if not new:
        return 0, None
    lines[last + 1:last + 1] = [indent + "- " + x for x in new]
    path.write_bytes(nl.join(lines).encode("utf-8"))
    return len(new), None


def main(tsv, root):
    root = Path(root)
    with open(tsv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    moved, retired, current, skipped, chains = [], [], [], [], {}
    for r in rows:
        act, path, pid = (r.get("action") or "").strip(), (r.get("path") or "").strip(), (r.get("id") or "").strip()
        src = root / path
        if act == "retire":
            if src.is_file():
                src.unlink()
                retired.append(path)
            else:
                current.append(path)
            continue
        if act != "move":
            skipped.append(path + ": unknown action " + act)
            continue
        dst = root / (r.get("new_path") or "").strip()
        binders = [b.strip() for b in (r.get("binder") or "").split(",") if b.strip()]
        if not src.is_file():
            if dst.is_file():
                current.append(path)
                for b in binders:
                    chains.setdefault(b, []).append(pid)
            else:
                skipped.append(path + ": file not found")
            continue
        if dst.exists():
            skipped.append(path + ": " + r["new_path"] + " already exists")
            continue
        try:
            text, err = stamp(src.read_bytes().decode("utf-8"), pid, binders, (r.get("fix") or "").strip())
        except Exception as e:  # never let one file sink the run; report it
            text, err = None, "could not read: " + type(e).__name__ + " " + str(e)[:80]
        if err:
            skipped.append(path + ": " + err)
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(text.encode("utf-8"))
        src.unlink()
        moved.append(path)
        for b in binders:
            chains.setdefault(b, []).append(pid)
    appended = 0
    for b, ids in chains.items():
        bp = root / "REPO_PAGES" / "BINDERS" / (b + ".md")
        try:
            n, err = chain_append(bp, ids) if bp.is_file() else (None, "binder file not found")
        except Exception as e:
            n, err = None, "could not edit: " + type(e).__name__ + " " + str(e)[:80]
        if err:
            skipped.append("chain " + b + ": " + err)
        else:
            appended += n
    out = [
        "pages: flatten " + str(len(moved)) + " pages into REPO_PAGES, retire " + str(len(retired))
        + " (engine migration 2026-12-21)",
        "",
        "rows " + str(len(rows)) + " · moved " + str(len(moved)) + " · retired " + str(len(retired))
        + " · already done " + str(len(current)) + " · skipped " + str(len(skipped))
        + " · chain entries appended " + str(appended),
    ]
    if skipped:
        out += ["", "skipped:"] + ["- " + s for s in skipped]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
