# HydroShare standalone Python client

[Survey.ipynb](Survey.ipynb) uses the generated client for all repository API operations. It searches Discover, reads My Resources, creates one private draft per run, edits authored metadata with an ETag, uploads synthetic CSV and GeoTIFF files, verifies downloads, waits for canonical JSON-LD and inspects sharing. Optional steps grant and revoke viewer access and verify a direct S3 read. Each draft remains available for review. No publication or DOI operation runs.

## Run from this directory

Use Python 3.12 with a desktop browser session. In a checkout, the package is in `generated/`. In the downloadable kit install the included wheel in its place. Start Jupyter from this directory so it can import `pilot_session.py`.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install ./generated  # kit users run python -m pip install ./*.whl instead
python -m pip install jupyterlab ipykernel playwright boto3
python -m playwright install chromium
jupyter lab Survey.ipynb
```

Set these variables before launching Jupyter, or edit the non-secret configuration in the first cell.

| Target | HS_ORIGIN | HS_LOGIN | Direct S3 |
| --- | --- | --- | --- |
| Local Keycloak pilot (default) | http://127.0.0.1:19680 | browser | Port 19681 |
| Local Basic Compose | http://127.0.0.1:19190 | basic | Set HS_PROXY_PORT=19191 |
| Scientific trial | https://hs-check-scientific-tewbhhaicq-uc.a.run.app | browser | Fixed trial S3 endpoint |

Browser mode opens a fresh Chromium window. Complete the normal sign-in and leave it open until the last cell. The trial requires an approved Google IAP account and a separate repository session through Keycloak. Browser mode uses Playwright's same-origin request context for the generated HTTPX client. It never exports session cookies. The cloud API session is unverified. A CLI identity token was rejected with HTTP 401 on GET /api/config. No programmatic OAuth client is configured on the service. An identity provider may reject automated browsers. If sign-in is blocked use the local pilot. No service-account access or cloud Basic authentication is assumed. On expiry reconnect and resume using the existing draft ID. Re-running the creation cell makes another draft.

Basic mode is limited to loopback. Enter credentials only at the prompt. The captured OpenAPI contract declares HTTP Basic. For this reason the browser session adapter is supplied separately and the generated bearer-token helper is unused. A plain SDK script can use `from pilot_session import connect`, `client = connect(origin, "browser")` and the same synchronous endpoint calls as the notebook. Close the HTTPX client in a finally block.

- Set `HS_TEST_READER_ID` only for a consenting test account. The notebook refuses a pre-existing direct grant. If interrupted during sharing, inspect Manage Access on the new draft and remove the test grant.
- Set `HS_DIRECT_S3=1` to exercise boto3 with the draft's 15-minute scoped credentials. The notebook sends them only to the trial's separate signed endpoint or a loopback proxy. Keep credentials and debug logs out of outputs. Single-object uploads are limited to 10 MiB. Multipart is unsupported.
- Review outputs before sharing a notebook. They can include private IDs and titles. The distributed copy contains no execution output.

## Regenerate from the API

The included OpenAPI 3.1 document was obtained from the isolated scientific Keycloak build of the standalone API. It contains 35 operations on 25 paths. Use the scientific profile to retain the GeoTIFF schemas. Refresh only from a trusted instance and review the contract diff. The generator runs with uv, Python 3.12, openapi-python-client 0.27.1 and Ruff 0.17.8. Regeneration replaces the generated module, setup script and formatter settings.

```sh
curl --fail --silent --show-error http://127.0.0.1:19680/openapi.json | python -m json.tool > candidate.json
# Inspect candidate.json before replacing openapi.json
sh generate.sh
python -m pip install --force-reinstall ./generated
python -m pip wheel --no-deps ./generated --wheel-dir dist
```

The notebook uses the generated sync_detailed methods, typed request models and raw response content for JSON-LD, downloads and variable Discover results. Preserve quoted ETags, and pass safe relative filenames. The generated path formatter interpolates names directly. Avoid URL delimiters and untrusted paths. The application rejects unsafe object names.
