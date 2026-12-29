"""Create private local fixture credentials once. Never provision a remote account."""

from runtime.settings import resources
import secrets
from pathlib import Path

directory = Path(".local")
directory.mkdir(mode=0o700, exist_ok=True)
for sub in ["remote", "users", "oauth"]:
    (directory / sub).mkdir(mode=0o700, exist_ok=True)
for name in ["minio", "overlay", *resources.values()]:
    path = directory / ("" if name == "minio" else "users") / name
    if not path.exists():
        path.touch(mode=0o600, exist_ok=False)
        path.write_text(secrets.token_hex(24))
