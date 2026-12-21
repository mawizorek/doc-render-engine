# binder-nav: the sidebar comes from binders, not folders

No build number (see `next-build-spec.md`). Scoped 2026-12-20, Michael + Dexter. Rulings log: ClickUp task *Mainstage Milo (Opus 5.5) · uritp-docs clearing sweep: short-code URLs, REPO_PAGES flatten, new-pages feed · Dec 20*. Builds on `binder-type.md`. Revises B2, B3, B5 and §4 items 2 + 5 there.

Why: short codes make the address flat and permanent. Folders stop carrying meaning, so the sidebar needs a source that isn't the filesystem.

## §1 Rules (RULED 2026-12-20)

- **N1 · One page-side key: `binder:`.** A string or a list of binder ids. The first entry is the page's **home**. The others are extra memberships. No `also:` key and no second word.
- **N2 · Home is required.** A page with no `binder:` and in no chain lands in `binder-unfiled`. A page a chain lists but that declares nothing: the chain is its claim.
- **N3 · The binder page owns order.** Its `chain:` (B1, unchanged) lists ids in order, with `{section, subtitle}` headers (B6, unchanged).
- **N4 · Membership = the binder's `chain:` + every page claiming the binder.** Order = the chain.
- **N5 · Reconcile by write-back.** A page claims binder X and X's chain lacks it → the bot appends the id under a `section: Unsorted` header at the end of X's chain and commits. Michael only reorders. Warnings alone pile up unread.
- **N6 · A dead id in a chain = build FAILS.** It means an id changed, which breaks forwarding and printed QR codes.
- **N7 · No binder kinds.** `type: binder` stays the page type. A "doc set" is a top-level binder, not a new concept.
- **N8 · Binders nest.** A chain may list another binder. It draws as a branch in the sidebar. Revises B3's refusal and §4 item 2.
- **N9 · A cycle = build FAILS**, naming every binder in the loop.
- **N10 · Sections are headers, not pages.** No address, no file.

## §2 Dexter's calls (proposed, overrule any)

- **D1 · Roots.** The sidebar's top level = the chain of `binder-root`, the one hand-curated menu. A binder unreachable from root still builds and is reported as an orphan.
- **D2 · Breadcrumbs follow the home chain only.** One trail per page, however many binders show it.
- **D3 · Active branch.** A page shown in several binders highlights the one the reader came from, via the existing `?via=` (`flow-context.md`), else its home.
- **D4 · Visibility wins.** `unlisted` and `hidden` members never draw, whatever a chain says. A binder's `router:` curtains its whole branch until the code is entered.
- **D5 · B5 revised, not deleted.** Binders own the SIDEBAR. Programs keep prev/next and strips. Two layers: where am I (binder) vs what's next (program).
- **D6 · Packets.** A nested binder expands in a packet too, same cycle rule. Programs still expand one level (B3).
- **D7 · `binder-unfiled` is a real file** under `REPO_PAGES/BINDER/`, `status: unlisted`. The bot writes into its chain like any other binder.
- **D8 · The old flag.** `binder: true|false` → a failure with the B2 retirement message.
- **D9 · Failures raise only under `nav_source: binders`** (site.yml). Until then they print as `WILL FAIL` in `missing_required`, so the shadow run can't take a live site down over today's known dead ids.
- **D10 · The bot commits straight to the content repo's default branch.** Chain-only diffs. A PR per new page is friction nobody clears. (RULED, Dexter, 2026-12-20, delegated by Michael.)

## §3 Build order (across the sweep)

1. Drop `unlisted` pages from published `doc-index.json`, `doc-refs.json` and `sitemap.xml`.
2. Short codes + forwarding stubs from the 12-20 snapshot.
3. **This spec:** `binder:` claims, write-back bot, sidebar from binders running in shadow beside folder nav until they match.
4. Flatten into REPO_PAGES.
5. Router on the newest-pages utility page; tight home page.

## §4 As built (2026-12-20, this PR)

1. `docrender/bindertree.py` (NEW): membership union (N4), homes (N1, N2), nesting (N8), cycles (N9), dead ids (N6), the retired flag (D8), visibility (D4), and `shadow()`, which prints the sidebar binders WOULD draw into `notes`.
2. `hooks/00c_nav.py`: calls `bindertree.shadow()` after the prev/next rewire.
3. `docrender/unlistedout.py` (NEW) + `hooks/09_index.py`: step 1 of §3. Unlisted ids leave `state.PAGES`/`state.REFS` before docindex writes, and the sitemap (+ `.gz`) is scrubbed after.
4. `bin/reconcile_binders.py` (NEW): the bot. Dry run by default, `--write` edits chain text in place, comments and key order kept, flow-style chains refused.
5. `docrender/binder.py`: the B2 legacy-flag preset and its `_flag` report are gone (bindertree owns the report now).
6. Tests: `tests/test_bindertree.py` (NEW, 10), `tests/test_binder.py` presets test updated. Both pass against stub `state`/`nav`. No MkDocs build run.

## §5 Not built yet

1. Bot wiring: content repos hold no workflow, so the engine's publish workflow runs `reconcile_binders.py --write` on the checked-out content and pushes.
2. The real sidebar swap under `nav_source: binders` (needs the shadow diff clean on Milo's fixture first).
3. D3 `?via=` highlighting, D4 binder routers.
4. D6: `collection.expanded()` still refuses a nested binder in packets.
5. Index row in `next-build-spec.md`.

## §6 Test content

Milo is grouping `uritp-docs` into a small set of binders as the fixture: one nested binder, one page in two binders, `binder-root`, and a few claims left out of their chains on purpose so the bot has work.
