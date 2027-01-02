# Dragon History

Part of the Dragonfly project. Full-text history of mathematics archive:
22,216 pages extracted to JSON, rendered by one central page
(`central.html`) for every JSON type, with photos and a stable
Dragon History identifier (DH-...) on every page.

Build is automatic (GitHub Actions, `.github/workflows/pages.yml`):
downloads the public source ZIP from Archive.org
(`mac-tutor-2025`), runs `build/producao.py`, and deploys GitHub Pages.
No manual batches.

**IMPORTANT (Paulo, 2027-01-01): to update a page on the site, run the
Vigia.** A JSON committed only under `novos/**` does NOT trigger the
Pages build (`paths-ignore: novos/**`), and the site keeps showing the
old delta package. After committing a new/changed JSON in `novos/`,
run the Vigia workflow (`.github/workflows/vigia.yml`, Run workflow on
main): it registers the JSON, regenerates `delta/` and publishes.
Build green alone is not proof the page updated; verify the live page.

Source text adapted from the MacTutor History of Mathematics Archive
(J. J. O'Connor & E. F. Robertson), licensed under CC BY-SA 4.0.
Images and Extras pages may carry separate rights.

## Who built this / where everything is
Built and maintained by **andradepsageral@gmail.com** (Muse team account).
See `IDENTIFICACAO.md` in this repo: accounts (not Andrade PSA — that is
Paulo's Cloudflare account for the fly10 easy address only), watcher
locations (`build/vigia_mactutor.py`, Vigia Central Cloudflare), reports
and where to edit each part.

## Cadastro fácil / organograma
New entry without touching code: use `cadastro/index.html` (form, no API)
or drop a JSON in `novos/` (see `novos/README.md`); the build validates it
(duplicate/invalid barred), assigns the identifier and index entry with
categories. Map of the whole project: `ORGANOGRAMA.md`.
