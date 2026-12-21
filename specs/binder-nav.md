# binder-nav: the sidebar comes from binders, not folders

No build number (see `next-build-spec.md`). Scoped 2026-12-20 by Michael + Dexter, revised 22:44 by Michael + Milo. Rulings log: ClickUp task *Mainstage Milo (Opus 5.5) · uritp-docs clearing sweep · Dec 20*. Builds on `binder-type.md`, and revises B2, B3, B5 and §4 items 2 + 5 there.

Why: short codes make addresses flat and permanent. Folders stop carrying meaning, so the sidebar needs a source that isn't the filesystem.

## §1 Rules (RULED, rev 2026-12-20 22:44)

- **N1 · Every page carries `binder:`**, a list of binder ids, at least one. Binders carry it too, so a binder can sit in many binders and hold many. **All listed binders are equal.** There is no home and no weighting.
- **N2 · Unfiled.** A page that names no binder and sits in no chain is built and searchable, but isn't in the sidebar. The build report counts it.
- **N3 · `chain:` on a binder is order only.** Pages never carry sort order.
- **N4 · Membership = the binder's chain + every page naming the binder.**
- **N5 · Self-heal at BUILD time. No bot, no commits.** A page that names a binder its chain lacks renders at the end of that binder. The report lists it as UNORDERED for Michael to place.
- **N5b · Stale membership.** A chain entry whose page doesn't name that binder still renders, and the report flags it as STALE.
- **N6 · Dead id in a chain** (no page carries it) = failure.
- **N7 · No new types.** A binder whose members all live elsewhere (OSMD, First Rehearsal) is still `type: binder`.
- **N8 · Binders nest**, in both directions.
- **N9 · A cycle = failure**, naming every binder in the loop.
- **N10 · Sections stay in the chain** as `{section, subtitle}` headers. Later they move to a FileMaker page × binder × section join (Fiona).
- **N11 · `parent:` retires**, and so do folder-level `nav:` and `router:`, which move to binders.

## §2 Dexter's calls

- **D1 · Roots.** The sidebar's top level = the chain of `binder-root`. A binder unreachable from root is reported as an orphan.
- **D2 · First appearance is the real one.** MkDocs can place a page object once, so a page's first appearance in sidebar order is the real nav entry (active state, breadcrumbs). Every later appearance is a link. This is positional only and gives no binder weight (N1).
- **D3 · Active branch via `?via=`**: not built.
- **D4 · Visibility wins.** `unlisted` and `hidden` members never draw. Binder routers aren't built yet.
- **D5 · B5 revised.** Binders own the SIDEBAR. Programs keep prev/next and strips.
- **D6 · Packets:** a nested binder expands in a packet. Not built.
- **D8 · The old flag**, `binder: true|false` = failure.
- **D9 · Failures are reported and skipped**, and abort only under `nav_strict: true`.
- ~~D7 `binder-unfiled`~~ and ~~D10 bot commits~~ are both RETIRED by N2/N5.

## §3 Build order (across the sweep)

1. Drop `unlisted` pages from `doc-index.json`, `doc-refs.json` and `sitemap.xml`. **Live.**
2. Short codes + forwarding stubs from the 12-20 snapshot.
3. **This spec.** Live on uritp (`nav_source: binders`).
4. Flatten into REPO_PAGES.
5. Router on the newest-pages utility page. Git dates in the index are **live**.

## §4 As built

1. `docrender/bindertree.py`: membership, unordered, stale, unfiled, cycles, dead ids, the old flag. `shadow()` runs when not live.
2. `docrender/bindernav.py` + `hooks/00_instance.py`: the swap, under `nav_source: binders`.
3. `docrender/unlistedout.py` + `docrender/pagedates.py` + `hooks/09_index.py`.
4. Tests: `test_bindertree.py`, `test_bindernav.py`, `test_binder.py`.
5. RETIRED in rev 2: `bin/reconcile_binders.py`, `.github/workflows/reconcile.yml`.

## §5 Not built yet

D3, binder routers (N11), D6, and the index row in `next-build-spec.md`. Retiring `parent:` in the engine (breadcrumbs no longer read it under binders, but nothing reports it yet).

## §6 Content shape (Milo, settled 22:44)

Top level, in order: Departments, Productions, Production Management, Venues & Inventory, People & Roles, Courses. Departments holds Stage Management (with SM Handbook and SM Controlled Docs inside), Front of House (with Show Program / Playbill and Marketing inside), Lighting / HE, Audio, Scenic, Props, Costumes and Video / AVE. Safety stays out.
