# theatre-revival

Status: SPEC 2026-12-21. Owner: Dev Dexter (engine). Content moves: Mainstage Milo.

> Michael adopted Theatre Notes (`theatre-docs`) for craft knowledge that isn't Rochester-specific. uritp stays about the program.

## Rulings (Michael, 12-21 14:32)

- **Fix the build.** That's T1, and it comes first.
- **Inventory pages stay in uritp-docs.**
- **Vectorworks docs move to theatre.** So do the craft notes still in ClickUp, as proper repo pages.
- **No forwarding between the two sites.** They're separate IP. A page that moves leaves its uritp addresses behind on purpose.

## T1. Fix the hang (blocker)

Theatre hasn't published since 2026-08-04. Its render **hangs** instead of failing (build.yml note, 08-05). Every routine run since has sat until the 15-minute job timeout, which is why the Actions list reads "cancelled" across the board even though uritp deploys fine.

- **Watchdog** (`hooks/00_instance.py`, CI only): at 10 minutes it writes every thread's stack into the **run summary** and exits red.
- Next: read the stuck line, fix the cause, remove the watchdog.
- Suspects, unverified: a regex backtracking on the 130-row circuit-schedule tables (`theme: database`), the `peers: template` index fetch with no timeout, or `generate-snippets.py` / `.vscode/` in the content root.

## ~~T2. Cross-site forwards~~ (dropped)

Refused by the ruling above: separate IP, no forwarding.

## T3. Links across (open)

`@theatre:<id>` already resolves between peers, so nothing needs building. Still open: given "separate IP", should uritp pages link to theatre pages at all? Until Michael says, Milo doesn't add cross-site links.

## T4. Same switches as uritp, later

Turn on `nav_source: binders`, `short_urls: true` and `source_trace` for theatre once it has a binder-root and a few pages. One site.yml edit, after T1.

## Order

T1, then Milo moves pages, then T4.
