# print-menu

Status: BUILT 2026-12-21. Not yet clicked through in a browser.

> Michael: *"i don't like the page of 'build stack' before printing. so i think it's a different menu window and i don't need to see that version of the code unless it renders a page preview in the site before print."*

## What changed

- **The printer icon opens one small window** (`assets/printmenu.js`) instead of the printctl panel. It offers Print this page, Print settings (the old panel, unchanged), the binders this page is in, all binders (filterable), and Pick pages by hand (the old stack builder).
- **A binder goes straight to the in-site preview.** `drPrintCompose.show(locs, title)` loads the page list, sets the stack and builds the preview without showing the stack screen. Composer ruling 6 (preview before print, never auto-print) still holds.
- **The preview bar** reads Settings / Edit pages / Exit / Print, plus Copy text (copytext.js). "Edit stack" is now "Edit pages". It's the only way back into the stack screen.

## Calls (Dexter)

- **M1.** printctl.js isn't edited (21 KB, at the read ceiling). printmenu.js catches clicks on `.dr-printctl__trigger` in the capture phase. Print settings re-clicks the trigger with a pass flag.
- **M2.** "This page is in" matches the current URL against `binders.json` page locations. Since #326 those include pages inside nested binders, so a handbook page also lists Departments and Home.
- **M3.** Print this page calls `window.print()` directly. A single page doesn't need a preview: it's already on screen.

## Not verified

`node --check` is clean. **No browser run.** The likeliest first failures:

1. printctl binds its trigger in a way the capture listener doesn't intercept, so both open.
2. `binders.json` locations don't match short-URL pages (`here()` compares against the built URL).
3. The window's z-index sits under Material's header on mobile.

Acceptance: tap the printer, see the window, tap a binder, land on the preview, Print. Then Edit pages opens the stack. Then Settings opens the old panel.
