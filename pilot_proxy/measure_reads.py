"""Synthetic five-resource reads, fixed 100ms per API call, no external traffic."""

from test_search_batch import fixture
from tempfile import TemporaryDirectory
from time import monotonic, time, sleep
from owned import access, source, Registered
from my_resources import listing
from pilot_search import search

with TemporaryDirectory() as root:
    h = fixture(root, None)
    old = h.provider.call
    h.provider.delay = 0.1

    def call(path, token, **kw):
        if path == "/hsapi/resource/":
            sleep(0.1)
            return dict(results=[dict(resource_id=f"{i:032x}", resource_title="sample") for i in range(5)])
        if "/scimeta/" in path:
            sleep(0.1)
            return {}
        return old(path, token)

    h.provider.call = call
    deadline = time() + 300

    def measure(label, fn):
        start = monotonic()
        fn()
        print(label, round(monotonic() - start, 3), flush=True)

    def resources():
        rows = listing(h.provider, "fixture", deadline, {}, None, host=h)["rows"]
        assert len(rows) == 5

    def landing(saved):
        rid = "0" * 32
        sys, status, _ = access(h.provider, "fixture", rid, deadline)
        if saved:
            Registered(h, "s", rid).snapshot()
        else:
            source(h.provider, "fixture", rid, sys, status)
            access(h.provider, "fixture", rid, deadline)

    measure("resources", resources)
    measure("registered", lambda: landing(True))
    measure("legacy", lambda: landing(False))
    measure("search_auth_only", lambda: search(h, "s", {}, False))
    from search_scope import Grants

    h.local_search = True
    h.grants = Grants(h, "s")
    h.grants.refresh()
    h.provider.requests.clear()
    measure("search_local_only", lambda: search(h, "s", {}, False))
    assert not h.provider.requests
