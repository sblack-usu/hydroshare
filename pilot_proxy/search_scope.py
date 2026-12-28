"""Only the beta pilot uses short-lived, in-memory search grants."""

import threading
import time
from concurrent.futures import ThreadPoolExecutor
from owned import records, parallel_reads, edit_restriction
from beta_login import require, INFO


class Grants:
    def __init__(self, host, sid):
        self.host, self.sid = host, sid
        self.current = None
        self.wake = threading.Event()
        self.lock = threading.Lock()
        self.generation = 0

    def invalidate(self):
        with self.lock:
            self.generation += 1
            self.current = None
            self.wake.set()

    def deny(self, rid):
        current = self.current
        if current and rid in current[2]:
            self.invalidate()

    def refresh(self):
        host = self.host
        generation = self.generation
        start = time.monotonic()
        token, deadline = host.sessions[self.sid]
        api = host.provider
        require(time.time() < deadline and api.call(INFO, token=token)["username"] == "sblack")

        def grant(rid):
            prefix = "/hsapi2/resource/" + rid
            role, share, sys = parallel_reads(
                api,
                token,
                prefix + "/permission/json/",
                prefix + "/sharing_status/json/",
                "/hsapi/resource/" + rid + "/sysmeta/",
            )
            require(sys["resource_id"] == rid)
            return role["permission"] == "owner" and not edit_restriction(sys, share["sharing_status"])

        ids = frozenset(records(host))
        with ThreadPoolExecutor(max_workers=6) as pool:
            allowed = frozenset(r for r, ok in zip(ids, pool.map(grant, ids)) if ok)
        with self.lock:
            require(
                time.time() < deadline
                and time.monotonic() < start + 30
                and generation == self.generation
                and host.sessions.get(self.sid) == (token, deadline)
            )
            self.current = (start + 30, ids, allowed)
        print("pilot_scope refresh_ms=%d" % round((time.monotonic() - start) * 1000), flush=True)

    def run(self):
        while self.sid in self.host.sessions and time.time() < self.host.sessions.get(self.sid, (None, 0))[1]:
            self.wake.clear()
            try:
                self.refresh()
            except Exception:
                self.current = None
            self.wake.wait(20 if self.current else 5)
        self.current = None

    def allowed(self, sid):
        current = self.current
        require(
            self.host.grants is self
            and sid == self.sid
            and sid in self.host.sessions
            and time.time() < self.host.sessions[sid][1]
            and current
            and time.monotonic() < current[0]
            and current[1] == frozenset(records(self.host))
        )
        return current[2]


def start(host, sid):
    host.grants = Grants(host, sid)
    threading.Thread(target=host.grants.run, daemon=True).start()
