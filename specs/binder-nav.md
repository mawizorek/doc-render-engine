# binder-nav: the sidebar comes from binders, not folders

No build number (see `next-build-spec.md`). Scoped 2026-12-20, Michael + Dexter. Rulings log: ClickUp task *Mainstage Milo (Opus 5.5) · uritp-docs clearing sweep: short-code URLs, REPO_PAGES flatten, new-pages feed · Dec 20*. Builds on `binder-type.md`. Revises B2, B3, B5 and §4 items 2 + 5 there.

Why: short codes make the address flat and permanent. Folders stop carrying meaning, so the sidebar needs a source that isn't the filesystem.

## §1 Rules (RULED 2026-12-20)

- **N1 · One page-side key: `binder:`.** A string or a list of binder ids. The first entry is the page's **home**. The others are extra memberships. No `also:` key and no second word.
- **N2 · Home is required.** A page with no `binder:` and in no chain lands in `binder-unfiled`. A page a chain lists but that declares nothing: the chain is its claim.
- **N3 · The binder page owns order.** Its `chain:` (B1, unchanged) lists ids in order, with `{section, subtitle}` headers (B6, unchanged).
- **N4 · Membership = the binder's `chain:` + every page claiming the binder.** Order = the chain.
- **N5 · Reconcile by write-back.** A page claims binder X and X's chain lacks it → the bot appends the id under a `section: Unsorted` header at the end of X's chain and commits. Michael only reorders.
- **N6 · A dead id in a chain = build FAILS.** It means an id changed, which breaks forwarding and printed QR codes.
- **N7 · No binder kinds.** `type: binder` stays the page type. A "doc set" is a top-level binder, not a new concept.
- **N8 · Binders nest.** A chain may list another binder. It draws as a branch in the sidebar.
- **N9 · A cycle = build FAILS**, naming every binder in the loop.
- **N10 · Sections are headers, not pages.** No address, no file.

## §2 Dexter's calls (proposed, overrule any)

- **D1 · Roots.** The sidebar's top level = the chain of `binder-root`, the one hand-curated menu. A binder unreachable from root is reported as an orphan.
- **D2 · Breadcrumbs follow the home chain only.** At its home a page is the real nav Page; everywhere else it's a Link.
- **D3 · Active branch** via `?via=` (`flow-context.md`), else home. Not built.
- **D4 · Visibility wins.** `unlisted` and `hidden` members never draw. A binder's `router:` curtains its branch (not built).
- **D5 · B5 revised.** Binders own the SIDEBAR. Programs keep prev/next and strips.
- **D6 · Packets.** A nested binder expands in a packet too. Not built.
- **D7 · `binder-unfiled` is a real file**, `status: unlisted`. The bot writes into it like any binder.
- **D8 · The old flag.** `binder: true|false` → failure.
- **D9 · Failures raise only under `nav_source: binders`.** Until then they print as `WILL FAIL`.
- **D10 · The bot commits straight to the content repo's main.** (RULED, Dexter, delegated by Michael.)

## §3 Build order (across the sweep)

1. Drop `unlisted` pages from published `doc-index.json`, `doc-refs.json` and `sitemap.xml`. **Built.**
2. Short codes + forwarding stubs from the 12-20 snapshot.
3. **This spec.** Built, gated.
4. Flatten into REPO_PAGES.
5. Router on the newest-pages utility page; tight home page. Git dates in the index: **built**.

## §4 As built (2026-12-20)

1. `docrender/bindertree.py`: membership, homes, nesting, cycles, dead ids, the old flag, visibility; `shadow()` prints the would-be sidebar into `notes` (hook 00c).
2. `docrender/bindernav.py` + `hooks/00_instance.py`: the live swap, ONLY under `nav_source: binders`, before 00b so prune/shape/seal/settle/chain run on the binder tree.
3. `docrender/unlistedout.py` + `hooks/09_index.py`: step 1.
4. `docrender/pagedates.py` (hook 09): `created`/`updated` from one `git log` onto each `doc-index.json` page. Skipped on a shallow clone.
5. `bin/reconcile_binders.py` + `.github/workflows/reconcile.yml`: the bot, every 15 min + dispatch, `uritp` only. No-op until a page claims a binder its chain lacks (or `binder-unfiled` exists).
6. `docrender/binder.py`: B2 legacy preset gone.
7. Tests: `test_bindertree.py` (10), `test_bindernav.py` (4), `test_binder.py` updated. Fake MkDocs classes; no real build yet.

## §5 Not built yet

1. D3 `?via=` highlighting, D4 binder routers, D6 nested-binder packets.
2. Index row in `next-build-spec.md`.
3. A real build. `publish.yml` checks out engine `main`, so nothing on this branch can be previewed until it merges. Merging is safe: the swap is gated, the bot is a no-op on today's content.

## §6 Test content

Milo is grouping `uritp-docs` into a small set of binders as the fixture: `binder-root`, `binder-unfiled`, one nested binder, one page in two binders, and a few claims left out of their chains on purpose.

Flip order: merge → preview publish, read the shadow sidebar + `WILL FAIL` lines → fix → `nav_source: binders` in `instances/uritp/site.yml` → preview → publish.
