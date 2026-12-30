# Archive presentation components

Adapted from [archive-only-hydroshare-poc at 2df1cfe](https://github.com/hydroshare/archive-only-hydroshare-poc/tree/2df1cfe07e3f2b3b1a7db07da11e8c612ce28e2c/frontend/src). Its README records the original HydroShare sources.

- The author profile, styles, identifier icons and Leaflet coverage map replace their counterparts in the existing component paths. The result table and resource sidebar share a map and parser. Only the worker preview needs its box reordered.
- The citation card and version notices use the archive resource page, derive and relations code. With no explicit citation, the card formats the existing creator, publication year when available, title and local landing URL. It never predicts a DOI. Version notices require an explicit relation label and URL. Only matching same-origin resource URLs are local links.
- Keep the existing authenticated API, paged directory, schema forms and file actions. Manifest references remain separate from human related links. No archive storage client, credentials or search service are used.

Run `node tests/ui/archive.mjs` with Node 22.18+ from the repository root. In each isolated Compose profile, run the Discover fixture and browser steps in `tests/check.sh`. Chromium intercepts clipboard writes and blocks external tiles. The checks exercise the local marker, extent and recenter controls.
