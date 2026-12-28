# Full Vue demo on port 18762

The original 6016 resource-v2 landing page and edit route are the default for this build. This is a loopback fixture. No beta credentials, Django service or external basemap are used.

1. The separate dist-full bundle is ready. With Docker running, use a fresh terminal:

```sh
cd ~/projects/hydroshare-pilot-combined
sh pilot_proxy/full_atlas.sh
```

2. Wait for http://127.0.0.1:18762/resource-v2/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa and open it. The reference is registered automatically from a generated GeoTIFF. Inspect Content, right-click extent.txt and select Preview. Check README and Spatial Coverage. The Leaflet outline uses extracted coordinates with external tiles disabled.
3. Choose Edit, change the title, leave the field, Save, then Back and reload. The full editor reads the authored object and merges in protected display values. The browser submits only editable properties via conditional S3 PUT. The signed proxy checks the bundled schema with Ajv, protects reserved fields and applies the upstream ETag. The fixture consumes the successful event synchronously, reuses extracted facts and updates the canonical document and Atlas Local. Choose Discover at the top of the landing page or open http://127.0.0.1:18762/ . Type the updated title in the main search box, click Search, then click the result title to return to the landing page. The underlying Vue component retains the upstream public-search placeholder even though this isolated fixture only exposes a mock owner's resource.
4. Ctrl-C in this terminal stops only this demo and cleans up its disposable Docker resources. State resets on restart. Port 18761, its dist directory and its launcher remain separate.

To rebuild with installed dependencies, stop the 18762 server and use `cd ~/projects/hydroshare-pilot-combined/discovery-atlas/frontend && sh full-build.sh`. For a clean dependency install use `sh pilot-build.sh` there. The legacy panel rebuild is opt-in via `sh pilot-build.sh panel` and should only be run with 18761 stopped.

For a headless test run this in the frontend directory while the full server is running. It changes the title of the disposable fixture.

```sh
EXPECT_ATLAS=1 HEADLESS_CHROME="$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1228/chrome-headless-shell-mac-arm64/chrome-headless-shell" NODE_PATH="$HOME/.npm/_npx/e41f203b7505f1fb/node_modules" node full-check.cjs
```

Verified on this Mac: full landing and edit routes, text preview, GeoTIFF listing, GDAL bounds and Leaflet layer, title persistence across reload, changed ETag, Atlas Local query and GeoTIFF facet. Source PUT and protected fields returned 403, malformed input 400, stale edit 412 with unchanged revision. Untested editor fields, external basemap tiles, remote data, durable asynchronous processing, live auth and hosted Atlas remain outside this check. The bundled schema validator skips optional format plugins. Generated README and extent text are local projections. For the fallback without Docker run `../hydroshare/.venv/bin/python -B pilot_proxy/full_demo.py` from the proxy checkout and omit EXPECT_ATLAS when testing.

See PILOT.md for the older regression panel.


## Discover verification

The actual cd.search-results.vue, cd.search.vue and Search model use the original /hsapi/discovery-atlas/search and /hsapi/discovery-atlas/typeahead GET routes. The local adapter uses a disposable pilot_full.discovery collection and fuzzy_search Atlas Local index. It checks current mock resource and source access before and after querying a specific generation. No file-level index is required. The single-resource implementation accepts term searches, a small subset of filters, first-page results and basic typeahead responses. Multi-page ordering, full filter semantics, fuzzy ranking and highlights are unverified. Unsupported filters return no rows. The full UI routes directly to Discover and does not use the old custom panel.

Headless Chromium saved Watershed as Bear River, checked the changed ETag and extracted geometry, submitted an unmatched search and saw zero results, searched Bear River through the original form and followed the result back to the same qualified ID. Run ../hydroshare/.venv/bin/python -B pilot_proxy/test_full_discovery.py from the proxy checkout for separate negative tests of stale access before and during search and typeahead. These use mock authority, not beta.
