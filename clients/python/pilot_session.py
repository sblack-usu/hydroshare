"""Interactive transport for the generated SDK. No browser cookies are exported."""

from concurrent.futures import ThreadPoolExecutor
from getpass import getpass
from urllib.parse import urlsplit

import httpx
from hydroshare_client import Client

TRIAL = "https://hs-check-scientific-tewbhhaicq-uc.a.run.app"


class BrowserSession(httpx.BaseTransport):
    """Keep Playwright's synchronous API off the Jupyter event loop."""

    def __init__(self, origin):
        self.origin = origin
        self.worker = ThreadPoolExecutor(max_workers=1)
        try:
            self.worker.submit(self._login).result()
        except BaseException:
            self.close()
            raise

    def _login(self):
        from playwright.sync_api import sync_playwright

        self.driver = sync_playwright().start()
        self.browser = self.driver.chromium.launch(headless=False)
        self.context = self.browser.new_context()
        page = self.context.new_page()
        page.goto(self.origin + "/", wait_until="domcontentloaded")
        print(
            "Sign in in the new browser window. Leave it open while running the notebook."
        )
        page.get_by_role("button", name="Sign out", exact=True).wait_for(timeout=240000)

    def _fetch(self, request):
        if not str(request.url).startswith(self.origin + "/api/"):
            raise ValueError("Only same-origin repository API calls are allowed")
        headers = {
            k: v
            for k, v in request.headers.items()
            if k in ("if-match", "if-none-match", "content-type", "accept")
        }
        headers["origin"] = self.origin
        try:
            result = self.context.request.fetch(
                str(request.url),
                method=request.method,
                headers=headers,
                data=request.read() or None,
                max_redirects=0,
                timeout=60000,
            )
        except Exception:
            raise RuntimeError(
                "Browser request failed. Check the session and reconnect."
            ) from None
        try:
            if 300 <= result.status < 400:
                raise RuntimeError("Session redirected. Sign in again.")
            safe = {
                k: v for k, v in result.headers.items() if k in ("content-type", "etag")
            }
            return httpx.Response(result.status, headers=safe, content=result.body())
        finally:
            result.dispose()

    def handle_request(self, request):
        return self.worker.submit(self._fetch, request).result()

    def _stop(self):
        if hasattr(self, "driver"):
            self.driver.stop()

    def close(self):
        if self.worker is not None:
            self.worker.submit(self._stop).result()
            self.worker.shutdown()
            self.worker = None


def connect(origin, mode):
    origin = origin.rstrip("/")
    url = urlsplit(origin)
    local = url.hostname in {"127.0.0.1", "localhost"} and url.scheme in {
        "http",
        "https",
    }
    if (
        origin != TRIAL
        and not local
        or url.username
        or url.password
        or url.path
        or url.query
        or url.fragment
    ):
        raise ValueError("Choose a loopback origin or the scientific trial URL")
    if mode == "browser":
        options = dict(transport=BrowserSession(origin))
    elif mode == "basic" and local:
        options = dict(
            auth=httpx.BasicAuth(input("Local username: "), getpass("Local password: "))
        )
    else:
        raise ValueError(
            "Use browser mode for Keycloak and IAP. Basic is loopback only."
        )
    http = httpx.Client(
        base_url=origin, timeout=60, follow_redirects=False, trust_env=False, **options
    )
    return Client(base_url=origin).set_httpx_client(http)
