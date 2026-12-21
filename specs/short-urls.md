# short-urls

Status: BUILT 2026-12-21, gated off (`short_urls: true` in site.yml turns it on). Never run in a real build yet.

Rulings (Michael, 2026-12-20 and 12-21):

- **S1.** The short code is the served URL, on screen and in print. The long `id` lives in the repo and frontmatter only.
- **S2.** Default code = 5 characters computed from the `id`. Alphabet without lookalikes: `23456789abcdefghjkmnpqrstuvwxyz`.
- **S3.** Optional `xt_id:` frontmatter. If it's set, valid and unique, it is the code. It's meant to match an external record id (a ClickUp task id, a FileMaker key). No history is kept for it.
- **S4.** Forwarding addresses: the folder path, the `id`, and the 5-char code when an `xt_id` displaced it.
- **S5.** The build checks collisions and never guesses. A clashing page keeps its folder URL and gets reported. Pin an `xt_id` to fix it.

Dexter's calls:

- **S6.** Codes sit at the site root (`site/k7m2q/`). A code that matches a top-level folder name is refused.
- **S7.** The home page stays `/`. Pages without an `id` keep their folder URL and get counted.
- **S8.** QR codes encode the served URL. Pin the `xt_id` before printing a QR from it.
- **S9.** Forwards are written as static redirect pages (meta refresh + JS, canonical, noindex) at stage 09. They never overwrite a real page.

Not built yet:

- Importing the 2026-12-20 snapshot (gh-pages `6acb876`, `doc-index.json`) as extra forwards. **Required before the REPO_PAGES flatten**, or the pre-flatten paths die.

Code: `docrender/shortcode.py`, `hooks/02_visibility.py`, `hooks/09_index.py`. Tests: `tests/test_shortcode.py`.
