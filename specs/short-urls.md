# short-urls

Status: BUILT 2026-12-21, ON for uritp (`short_urls: true` in site.yml). The first real build is pending.

Rulings (Michael, 2026-12-20 and 12-21):

- **S1.** The short code is the DEFAULT address, the one on screen and in print. The folder path and the `id` are **alternate** addresses that keep working.
- **S2.** Default code = 5 characters computed from the `id`. Alphabet without lookalikes: `23456789abcdefghjkmnpqrstuvwxyz`.
- **S3.** Optional `xt_id:` frontmatter. If it's set, valid and unique, it is the code. It's meant to match an external record id (a FileMaker key, a ClickUp task id). No history is kept for it.
- **S4.** Alternate addresses that forward: the folder path, the `id`, and the 5-char code when an `xt_id` displaced it.
- **S5.** The build checks collisions and never guesses. A clashing page keeps its folder URL and gets reported. Pin an `xt_id` to fix it.
- **S10.** The page database lives in **FileMaker** (MAWnster), not ClickUp. ClickUp is project management, not record tracking. This retires the ClickUp mirror (`clickup-mirror.md`) as the page database.
- **S13.** FileMaker never writes `xt_id` (or anything else) back into a page file. It reads the repo. (12-21 09:55)
- **S14.** Pages are born in **both** places. A FileMaker record can exist before its file. It picks the `id` first, so its code and served URL are known before the file exists. Whoever writes the file uses that `id`. (12-21 09:55)
- **S15.** **The diff is the feature.** FileMaker records with no file = pages still to write. Files with no record = pages still to register. (12-21 09:55)

Dexter's calls:

- **S6.** Codes sit at the site root (`site/k7m2q/`). A code that matches a top-level folder name is refused.
- **S7.** The home page stays `/`. Pages without an `id` keep their folder URL and get counted.
- **S8.** QR codes encode the served URL. Pin the `xt_id` before printing a QR from it.
- **S9.** Forwards are written as static redirect pages (meta refresh + JS, canonical, noindex) at stage 09. They never overwrite a real page.
- **S11.** The code uses the first 48 bits of the hash, so FileMaker and JavaScript can recompute it exactly without big numbers. Changed 2026-12-21, before any short URL had been served or printed.
- **S12.** Old addresses that the tree can no longer derive (a page that moved, a page retired into another) are listed per site in `instances/<slug>/forwards.tsv`: `from` (an old path, or `@old-id` for an old id plus its code, recomputed each build), `to` (a served id). Unserved targets are reported, never guessed. This replaces the planned snapshot import: the 2026-12-21 flatten map knew every old path exactly, so the forwards were written from it. Code: `docrender/forwards.py`, tests `tests/test_forwards.py`.
- **S16.** The S15 diff gets reported, and neither side auto-creates the other. A missing file is writing work and a missing record is a registration step, and both belong to a person. The engine has no say in this: a page with an `id` builds whether FileMaker knows it or not.

## C. Contract for outside readers (FileMaker)

The engine publishes no map from code to file, because that would be a public directory. A reader with the repo recomputes the code instead:

1. Take the page's `id:` exactly as written. Encode it as UTF-8.
2. SHA-256 it and keep the first 12 hex characters (6 bytes). Read those as one integer `n` (it stays under 2^48).
3. Do this 5 times: `r = mod(n; 31)`, append `ALPHABET[r]` (0-based), then `n = div(n; 31)`.
4. The 5 characters in the order produced are the code.
5. If the file has a valid `xt_id:`, the served code is the xt_id instead.

FileMaker: `Left ( HexEncode ( CryptDigest ( id ; "SHA256" ) ) ; 12 )`, then convert the hex to a number and run the loop in `While()`. 48 bits fits FileMaker's exact integers.

Test vectors. Refuse to sync if any of these don't match:

```
id                          first 12 hex    n                  code
binder-root                 a977d9cdb9e2    186332220340706    4phnr
binder-departments          2dd7225d9fa2    50402017779618     2h4dw
policy-emergency-contacts   2a967eb64fc4    46825859338180     8r4nq
URITP-PRP                   0c9564260bfc    13835769875452     pu6cm
a                           ca978112ca1b    222752054364699    sqpwv
```

Served URL = `<site_url><code>/`. Alternate addresses = `<site_url><folder path>/` and `<site_url><id>/`.

Code: `docrender/shortcode.py`, `docrender/forwards.py`, `hooks/02_visibility.py`, `hooks/09_index.py`. Tests: `tests/test_shortcode.py`, `tests/test_forwards.py`.
