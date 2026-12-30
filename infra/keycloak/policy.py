"""Synchronize an existing local development realm. Never address an external server."""

import json
import os
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

base = "http://127.0.0.1:19683/auth"
password = dict(
    line.split("=", 1) for line in Path(".env").read_text().splitlines() if "=" in line
)["KC_ADMIN_PASSWORD"]
payload = urlencode(
    dict(
        grant_type="password",
        client_id="admin-cli",
        username="localadmin",
        password=password,
    )
)
token = json.load(
    urlopen(base + "/realms/master/protocol/openid-connect/token", payload.encode())
)["access_token"]
headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json"}
url = base + "/admin/realms/river"
verify = os.environ.get("REQUIRE_VERIFIED_EMAIL", "false") != "false"
if json.load(urlopen(Request(url, headers=headers)))["verifyEmail"] != verify:
    urlopen(
        Request(
            url, json.dumps({"verifyEmail": verify}).encode(), headers, method="PUT"
        )
    )
assert json.load(urlopen(Request(url, headers=headers)))["verifyEmail"] == verify
print("Local realm requires email confirmation:", verify)
