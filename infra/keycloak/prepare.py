"""Generate secrets for this isolated local project once. Never use shared credentials."""

from pathlib import Path
import secrets
import os

os.umask(0o077)
p = Path(".env")
if not p.exists():
    with p.open("x") as f:
        for name in (
            "SIGN_KEY",
            "STORE_KEY",
            "BOB",
            "PG_KEY",
            "KC_DATABASE_PASSWORD",
            "KC_ADMIN_PASSWORD",
            "KC_LINK",
            "KC_SECRET",
            "LEGACY_PASSWORD",
        ):
            f.write(name + "=" + secrets.token_hex(32) + "\n")
