"""Opt-in loopback OAuth checkpoint. No fixture routes or provider secrets in logs."""

import base64
from contextlib import contextmanager
from datetime import datetime
import hashlib
import os
import re
import secrets
import stat
import time
from urllib.parse import urlencode, quote

import requests

BETA = "https://beta.hydroshare.org"
CALLBACK = "http://127.0.0.1:18762/auth/callback"
ACCOUNTS = "/hsapi/user/service/accounts/s3/"
INFO = "/hsapi/userInfo/"


def require(condition):
    if not condition:
        raise PermissionError("Beta check failed")


def settings(path):
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW), "r") as stream:
        mode = os.fstat(stream.fileno())
        require(stat.S_ISREG(mode.st_mode) and not mode.st_mode & 0o077)
        values = {}
        for line in stream:
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            key, value = line.strip().split("=", 1)
            require(key not in values)
            values[key] = value.strip().strip("\"'")
    fixed = {
        "OAUTH_AUTHORIZE_URL": BETA + "/o/authorize/",
        "OAUTH_TOKEN_URL": BETA + "/o/token/",
        "OAUTH_REDIRECT_URI": CALLBACK,
        "USERINFO_URL": BETA + INFO,
        "S3_CREDENTIALS_URL": BETA + ACCOUNTS,
        "S3_CREDENTIALS_EXPIRY_DAYS": "1",
    }
    for name, expected in fixed.items():
        require(values.get("HYDROSHARE_" + name, expected) == expected)
    scope = values.get("HYDROSHARE_SCOPE", "read")
    require(scope in ("read", "read write"))
    client = values["HYDROSHARE_CLIENT_ID"]
    secret = values["HYDROSHARE_CLIENT_SECRET"]
    require(client and secret and not client.startswith("<") and not secret.startswith("<"))
    return client, secret, scope


def random_id():
    return secrets.token_urlsafe(32)


class Provider:
    def __init__(self, client, secret, scope, base=BETA):
        require(base == BETA or re.fullmatch(r"http://127\.0\.0\.1:[0-9]+", base))
        self.pool = requests.adapters.HTTPAdapter(pool_maxsize=12, pool_block=True, max_retries=0)
        self.base, self.client, self.secret, self.scope = base, client, secret, scope

    def call(self, path, method="GET", expected=200, token=None, **kw):
        headers = dict(kw.pop("headers", {}))
        if token:
            headers["Authorization"] = "Bearer " + token
        # Share only transport. Credentials and cookies stay request-local.
        session = requests.Session()
        session.trust_env = False
        session.mount(self.base + "/", self.pool)
        try:
            res = session.request(
                method, self.base + path, headers=headers, allow_redirects=False, timeout=10, **kw
            )
            require(res.status_code == expected)
            return res.json() if expected != 204 else None
        finally:
            session.adapters.pop(self.base + "/")
            session.close()

    def login(self, callback, state, verifier):
        challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
        return (
            self.base
            + "/o/authorize/?"
            + urlencode(
                dict(
                    response_type="code",
                    client_id=self.client,
                    redirect_uri=callback,
                    state=state,
                    scope=self.scope,
                    code_challenge=challenge,
                    code_challenge_method="S256",
                )
            )
        )

    def exchange(self, callback, code, verifier):
        issued = self.call(
            "/o/token/",
            "POST",
            data=dict(
                grant_type="authorization_code",
                client_id=self.client,
                client_secret=self.secret,
                code=code,
                redirect_uri=callback,
                code_verifier=verifier,
            ),
        )
        require(issued["token_type"].lower() == "bearer")
        require(set(issued.get("scope", self.scope).split()) == set(self.scope.split()))
        token = issued["access_token"]
        deadline = time.time() + min(900, int(issued["expires_in"])) - 5
        require(token and deadline > time.time())
        require(self.call(INFO, token=token).get("username") == "sblack")
        return token, deadline

    @contextmanager
    def credentials(self, rid, token, deadline, *, record=None, read_location=None):
        require(self.scope == "read write" and re.fullmatch("[0-9a-f]{32}", rid))
        require(deadline > time.time() + 60)
        require(self.call(INFO, token=token).get("username") == "sblack")
        root = "/hsapi2/resource/" + rid
        require(self.call(root + "/permission/json/", token=token)["permission"] == "owner")
        if read_location is None:
            require(self.call(root + "/sharing_status/json/", token=token)["sharing_status"] == "private")
        location = self.call("/hsapi/resource/s3/" + rid + "/", token=token)
        require(location["prefix"].rstrip("/") == rid + "/data/contents" and location["bucket"])
        if read_location is not None:
            require(
                location["bucket"] == read_location["bucket"] and location["zone"] == read_location["zone"]
            )
        require(deadline > time.time() + 30)
        if record is not None:
            record.append("private_owner_verified" if read_location is None else "read_owner_verified")
        issued = self.call(ACCOUNTS, "POST", 201, token, json={"expiry": 1})
        if record is not None:
            record.append("account_issued")
        key = issued["access_key"]
        require(re.fullmatch(r"sblack:[A-Za-z0-9_-]+", key))
        try:
            expiry = datetime.fromisoformat(issued["expiry"].replace("Z", "+00:00"))
            require(expiry.tzinfo and 5 < expiry.timestamp() - time.time() <= 86460)
            require(issued["secret_key"] and deadline > time.time())
            yield key, issued["secret_key"], min(deadline, expiry.timestamp() - 5)
        finally:
            self.call(ACCOUNTS + quote(key, safe=":"), "DELETE", 204, token)
            if record is not None:
                record.append("account_deleted")
