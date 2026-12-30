"""Render non-secret HTTPS realm settings. Keycloak expands the secret placeholders."""

from pathlib import Path
import json
import os
import sys

origin = os.environ["CHECKPOINT_ORIGIN"]
assert origin.startswith("https://") and "/" not in origin[8:]
realm = json.loads(Path("infra/keycloak/realm.json").read_text())
realm.pop("smtpServer")
realm["sslRequired"] = "all"
client = realm["clients"][0]
client["redirectUris"] = [origin + "/api/oidc/callback"]
client["attributes"]["post.logout.redirect.uris"] = origin + "/"
json.dump(realm, sys.stdout)
