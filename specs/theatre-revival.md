# theatre-revival

Status: SPEC 2026-12-21. Owner: Dev Dexter (engine). Content moves: Mainstage Milo.

> Michael adopted Theatre Notes (`theatre-docs`) for craft knowledge that isn't Rochester-specific. uritp stays about the program and links across to it.

## T1. Fix the hang (blocker)

Theatre hasn't published since 2026-08-04. Its render **hangs** instead of failing (build.yml note, 08-05). On 12-21, `hooks/00_instance.py` gained a CI-only watchdog: after 15 minutes it prints every thread's stack and exits red.

- Read the stuck line from the first red theatre run, fix the cause, then remove the watchdog.
- Suspects, unverified: a cross-site `@peer:` resolve fetching a peer index with no timeout, `generate-snippets.py` or `.vscode/` being picked up as content, or a self-referencing chain.

## T2. Cross-site forwards (new engine work)

Short-URL forwards (`short-urls.md` S4) only cover addresses within one site. A page that **moves from uritp to theatre** needs its uritp addresses (code, id, folder path) to keep working.

- When a page leaves uritp, its uritp code, `<id>/` and folder path forward to the theatre URL.
- Source: a row in `forwards*.tsv` with an absolute target. The format needs checking against the 12-21 forwards files first.
- Never duplicate a page across sites. An id lives in exactly one content repo. The build reports an id that exists in two peers.

## T3. Links back

uritp pages link to moved craft pages with `@theatre:<id>`, which already resolves through the peer's `doc-index.json`. Nothing to build. Milo rewrites the links as he moves pages.

## T4. Same switches as uritp, later

Turn on `nav_source: binders`, `short_urls: true` and `source_trace` for theatre once it has a binder-root and a few pages. One site.yml edit, after T1.

## Order

T1, then T2 (before the first page moves), then Milo moves pages, then T4.
