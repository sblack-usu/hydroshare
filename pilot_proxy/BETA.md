# Current Vue pilot

Follow [Pilot storage and eventual cutover](PILOT_STORAGE.md) for the active deployment. All metadata stays in pilot storage. The historical write probe and remote metadata experiments are retired.

# Opt-in beta OAuth checkpoint

The fixture and this command are separate processes. Both use port 18762 because the callback address must match registration exactly. Leave the demo alone until ready to switch. When ready, stop only your full demo terminal with Ctrl-C. If the port is occupied, this command exits without stopping the other service.

## Login only

1. Register the confidential beta client below. Put the settings in the private file and run `chmod 600 ~/.config/hydroshare-pilot/beta.env`. Use a dedicated browser profile for this loopback session. Do not paste credentials or the callback URL with its code into chat.
2. From `~/projects/hydroshare-pilot-combined` run `../hydroshare/.venv/bin/python -B pilot_proxy/beta_login.py --beta`. This explicitly selects beta and reads the file at startup. The fixture launchers do not load it. Signing in starts only when you open http://127.0.0.1:18762/auth/login in the browser.
3. Complete HydroShare login and consent as sblack. The callback validates a five-minute one-use state bound to an HttpOnly cookie, exchanges the code with an S256 verifier and checks the bearer identity via userInfo. On success the fixed /auth/session page shows the verified username. The server stores one session in memory for at most 15 minutes, capped by token expiry. No refresh token is retained. End local session or press Ctrl-C. This does not revoke upstream OAuth access or end CUAHSI SSO.
4. If login fails, check the registered redirect and app type with the beta administrator. Do not disable PKCE or switch to production credentials. The login-only command never requests S3 credentials or creates a resource.

## Separate credential check, only after confirmed beta sign-in

After the private disposable resource is available and explicitly identified, restart with `--beta --probe-s3 DISPOSABLE_RESOURCE_ID` and the read write scope. Sign in again. Only the explicit button on the session page triggers a same-origin POST. The adapter verifies current sblack ownership, private status and contents prefix before requesting a one-day service account. It validates the returned identity and expiry, limits local use to the earlier of token and credential expiry and requests deletion of that new key on context exit. No object operations are performed. This check cannot prove resource-level scope of the upstream account. No prefix restriction is requested by the existing issuance API. Treat it as potentially user-wide. If issuance or cleanup is uncertain, check the test account in beta and revoke only the newly created test credential. Do not retry blind.

This is a standalone proof. No credential is wired into the Vue fixture or storage routing. The callback does not serve the Vue application. No live provider, key, resource or S3 endpoint was tested. The loopback cookie is path-scoped, not port-isolated. Use only on a trusted machine.

## Registration and local configuration

Use a new confidential **HydroShare OAuth application** on https://beta.hydroshare.org/o/applications/register/ as sblack. Name it HydroShare pilot local. Select Authorization code. Register only http://127.0.0.1:18762/auth/callback (exact host and slash convention). This is the standalone login server callback. If beta disallows loopback HTTP, pause for an approved HTTPS development origin. Do not change another client. No Swagger redirect is required.

Keep settings in ~/.config/hydroshare-pilot/beta.env, outside Git, private to the owner (mode 600). Do not paste values into chat. Only the opt-in login command reads this file. Set HYDROSHARE_SCOPE to read for the first check or omit it to default to read. The read write example below is for the later credential probe.

```dotenv
HYDROSHARE_CLIENT_ID=<new beta application ID>
HYDROSHARE_CLIENT_SECRET=<new beta application secret>
HYDROSHARE_OAUTH_AUTHORIZE_URL=https://beta.hydroshare.org/o/authorize/
HYDROSHARE_OAUTH_TOKEN_URL=https://beta.hydroshare.org/o/token/
HYDROSHARE_OAUTH_REDIRECT_URI=http://127.0.0.1:18762/auth/callback
HYDROSHARE_USERINFO_URL=https://beta.hydroshare.org/hsapi/userInfo/
HYDROSHARE_SCOPE="read write"
HYDROSHARE_S3_CREDENTIALS_URL=https://beta.hydroshare.org/hsapi/user/service/accounts/s3/
HYDROSHARE_S3_CREDENTIALS_EXPIRY_DAYS=1
```

Public observations: beta's registration and authorization routes redirect to sign-in. Beta's own client hydroshare_beta uses openid email and https://beta.hydroshare.org/oidc/callback/ with the issuer https://auth.cuahsi.org/realms/CUAHSI. The issuer advertises S256 in discovery. These are beta's upstream login settings, not authorization to reuse its client, and do not prove beta's downstream OAuth PKCE support. Beta's /o/.well-known/openid-configuration/ returned 404. A direct realm client would require separate administrator approval and verification of token audience and API acceptance.

FIMBox d76ca4f uses a confidential authorization code flow (src/fimbox_api/config.py, auth.py and storage.py). Its callback and exchange allowlist, state checks and server-side session approach are reusable. Its default login does not generate a PKCE challenge. The local command adds S256 and one-use state and suppresses callback request logs. Actual beta enforcement remains unverified. Test read alone first for identity, then read write for the disposable resource only. These are FIMBox defaults, not verified beta scope enforcement. Check the bearer identity is sblack and the resource is private and owned before requesting a one-day S3 account via POST with expiry 1. Verify the actual beta zone endpoint and prefix before signing any S3 request. Do not inherit production defaults. Verify replacement and revocation of test credentials and whether narrower scopes are available. Registration, session exchange, S3 access and client allowlists remain unverified.

## Offline tests

Run `../hydroshare/.venv/bin/python -B pilot_proxy/test_beta_login.py` from the proxy checkout. Both HTTP servers use temporary loopback ports. Only synthetic credentials and a temporary test settings file are used.
