"""No production credentials or external identity providers."""

import os
from repository_api.db import User, NATIVE
from repository_api.routers.oidc import resolve
from django.db import transaction
from fastapi import HTTPException
import httpx

assert NATIVE and os.environ["KC_SECRET"]
with transaction.atomic():
    original = User.objects.get(username="RiverPilot")
    proof = dict(
        sub="test-only",
        preferred_username="riverpilot",
        email_verified=True,
        email="proof@river.example",
    )
    for overrides in [
        {},
        {"email_verified": False, "roles": ["hydroshare-imported"]},
        {"preferred_username": "different", "email": original.email},
        {"preferred_username": "visitor"},
        {"preferred_username": "missing", "roles": ["hydroshare-imported"]},
    ]:
        try:
            resolve({**proof, **overrides})
        except HTTPException as exc:
            assert exc.status_code == 403
        else:
            raise AssertionError("Unauthorized link")
    claim = dict(proof, preferred_username="trialwrongsubject")
    user = resolve(claim)
    assert not user.has_usable_password()
    try:
        resolve(dict(claim, sub="stranger"))
    except HTTPException as exc:
        assert exc.status_code == 403
    else:
        raise AssertionError("Subject substitution")
    assert resolve(dict(claim, email="updated@river.example")).pk == user.pk
    transaction.set_rollback(True)
assert httpx.get("http://auth:8001/userKeycloak/RiverPilot").status_code == 401
assert (
    httpx.get(
        "http://api:8000/api/my-resources", auth=("RiverPilot", "bad")
    ).status_code
    == 401
)
print("PASS unverified, role, email, subject, internal endpoint and Basic denials")
