# binder-nav: the sidebar comes from binders, not folders

No build number (see `next-build-spec.md`). Scoped 2026-12-20, Michael + Dexter. Rulings log: ClickUp task *Mainstage Milo (Opus 5.5) · uritp-docs clearing sweep: short-code URLs, REPO_PAGES flatten, new-pages feed · Dec 20*. Builds on `binder-type.md`. Revises B2, B3, B5 and §4 items 2 + 5 there.

Why: short codes make the address flat and permanent. Folders stop carrying meaning, so the sidebar needs a source that isn't the filesystem.

## §1 Rules (RULED 2026-12-20)

- **N1 · One page-side key: `binder:`.** A string or a list of binder ids. The first entry is the page's **home**. The others are extra memberships. No `also:` key and no second word.
- **N2 · Home is required.** A page with no `binder:` lands in `binder-unfiled`.
- **N3 · The binder page owns order.** Its `chain:` (B1, unchanged) lists ids in order, with `{section, subtitle}` headers (B6, unchanged).
- **N4 · Membership = the binder's `chain:` + every page claiming the binder.** Order = the chain.
- **N5 · Reconcile by write-back.** A page claims binder X and X's chain lacks it → on push to `main` the bot appends the id under a `section: Unsorted` header at the end of X's chain and commits. Michael only reorders. Warnings alone pile up unread.
- **N6 · A dead id in a chain = build FAILS.** It means an id changed, which breaks forwarding and printed QR codes. Never skipped quietly (today's `collection.py` skips and reports).
- **N7 · No binder kinds.** `type: binder` stays the page type. A "doc set" is a top-level binder, not a new concept.
- **N8 · Binders nest.** A chain may list another binder. It draws as a branch in the sidebar. Revises B3's refusal and §4 item 2.
- **N9 · A cycle = build FAILS**, naming every binder in the loop.
- **N10 · Sections are headers, not pages.** No address, no file.

## §2 Dexter's calls (proposed, overrule any)

- **D1 · Roots.** The sidebar's top level = the chain of `binder-root`, the one hand-curated menu. A binder unreachable from root still builds and is reported as `orphan binder`.
- **D2 · Breadcrumbs follow the home chain only.** One trail per page, however many binders show it.
- **D3 · Active branch.** A page shown in several binders highlights the one the reader came from, via the existing `?via=` (`flow-context.md`), else its home.
- **D4 · Visibility wins.** `unlisted` and `hidden` members never draw, whatever a chain says. A binder's `router:` curtains its whole branch until the code is entered.
- **D5 · B5 revised, not deleted.** Binders own the SIDEBAR. Programs keep prev/next and strips. Two layers: where am I (binder) vs what's next (program).
- **D6 · Packets.** A nested binder expands in a packet too, same cycle rule. Programs still expand one level (B3).
- **D7 · `binder-unfiled` is a real file** under `REPO_PAGES/BINDER/`, `status: unlisted`. The bot writes into its chain like any other binder.
- **D8 · The old flag.** `binder: true|false` → build fails with the B2 retirement message. Migration (§12 there) leaves zero expected.

## §3 Build order (across the sweep)

1. Drop `unlisted` pages from published `doc-index.json` and `sitemap.xml`.
2. Short codes + forwarding stubs from the 12-20 snapshot.
3. **This spec:** `binder:` claims, write-back bot, sidebar from binders running in shadow beside folder nav until they match.
4. Flatten into REPO_PAGES.
5. Router on the newest-pages utility page; tight home page.

## §4 Touch list (planned)

1. `docrender/collection.py`: membership union (N4), nested binders (N8), cycle check (N9), dead id → fail (N6). ~21.9 KB today: the union and tree go in a NEW `docrender/bindertree.py`.
2. `docrender/nav.py`: sidebar from `bindertree` behind a site flag `nav_source: binders` (shadow mode = build both, report the diff).
3. Reconcile bot: `bin/reconcile_binders.py` + a workflow on push to `main`. Edits chains only, never page bodies, never reorders.
4. `docrender/visibility.py`: D4 checks before a member draws.
5. `tests/test_bindertree.py`: union, unsorted append, nesting, cycle, dead id, unlisted member, multi-home `?via=`.

## §5 Test content

Milo is grouping `uritp-docs` into a small set of binders as the fixture: one nested binder, one page in two binders, and a few claims left out of their chains on purpose so the bot has work.

## §6 Open

- Index row in `next-build-spec.md`: owed in this PR.
- Does the bot commit straight to `main` or open a PR? Proposed: straight to `main`, chain-only diffs, because a PR per new page is friction Michael won't clear.
