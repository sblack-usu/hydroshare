"""Run python -m unittest test_beta in the API container. No external calls."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from http.cookies import SimpleCookie
from urllib.parse import urlsplit, parse_qs
import base64
import hashlib
import time

from fastapi import HTTPException
import beta_access as access
from beta_login import Provider, CALLBACK


class Login(TestCase):
    def test_exchange_and_revoke(self):
        rid = "c" * 32
        api = Provider("fixture", "dummy", "read")
        request = SimpleNamespace(cookies={}, state=SimpleNamespace(), method="GET")
        with patch.object(access, "provider", return_value=api), patch.object(
            access, "zone_for", return_value="overlay"
        ), patch.object(api, "call") as call:
            login = access.login()
            access_header = login.headers["set-cookie"]
            query = parse_qs(urlsplit(login.headers["location"]).query)
            state = query["state"][0]
            request.cookies["compose_state"] = SimpleCookie(access_header)["compose_state"].value
            self.assertEqual(query["redirect_uri"], [CALLBACK])
            self.assertEqual(query["code_challenge_method"], ["S256"])
            call.side_effect = [
                {"token_type": "Bearer", "access_token": "local-only", "expires_in": 3600},
                {"username": "sblack"},
            ]
            reply = access.callback(request, state, "fixture")
            verifier = call.call_args_list[0].kwargs["data"]["code_verifier"]
            challenge = (
                base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
            )
            self.assertEqual(query["code_challenge"], [challenge])
            self.assertEqual(reply.headers["location"], "/my-resources")
            with self.assertRaises(HTTPException):
                access.callback(request, state, "fixture")
            session = next(iter(access.sessions))
            request.cookies["compose_login"] = session
            self.assertLessEqual(access.sessions[session][1] - time.time(), 900)
            call.side_effect = [
                {"permission": "owner"},
                {"sharing_status": "private"},
                dict(resource_id=rid, public=False, published=False, immutable=False, discoverable=False),
                dict(
                    prefix=rid + "/data/contents/",
                    zone="hydroshare",
                    bucket=access.zones["beta"]["bucket_name"],
                ),
            ]
            access.check(request, rid)
            access.location(request, rid)
            call.side_effect = [{"permission": "view"}]
            with self.assertRaises(HTTPException):
                access.check(request, rid)
            access.logout(request)
            with self.assertRaises(HTTPException):
                access.check(request, rid)

    def test_revoked_owner_filtered(self):
        from my_resources import listing

        api = Provider("fixture", "dummy", "read")
        a, b = "c" * 32, "d" * 32

        def call(path, **kw):
            if path == "/hsapi/userInfo/":
                return {"username": "sblack"}
            if path == "/hsapi/resource/":
                self.assertEqual(
                    kw["params"], {"page": 2, "count": 10, "owner": "sblack", "full_text_search": "river"}
                )
                return {
                    "results": [{"resource_id": r, "resource_title": "fixture"} for r in (a, b)],
                    "next": "ignored",
                }
            return {"permission": "owner" if a in path else "view"}

        with patch.object(api, "call", side_effect=call):
            result = listing(api, "fixture", time.time() + 600, 2, "river")
            self.assertEqual([r["id"] for r in result["rows"]], [a])
            self.assertTrue(result["more"])

    def test_account_cleanup_on_failure(self):
        from datetime import datetime, timezone, timedelta
        from beta_login import ACCOUNTS

        api = Provider("fixture", "dummy", "read write")
        rid = "d" * 32
        loc = {"prefix": rid + "/data/contents/", "bucket": "bucket", "zone": "hydroshare"}
        expiry = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        with patch.object(
            api,
            "call",
            side_effect=[
                {"username": "sblack"},
                {"permission": "owner"},
                loc,
                {"access_key": "sblack:fixture", "secret_key": "fake", "expiry": expiry},
                None,
            ],
        ) as call:
            with self.assertRaises(RuntimeError):
                with api.credentials(rid, "fake", time.time() + 600, read_location=loc):
                    raise RuntimeError("read failed")
            call.assert_called_with(ACCOUNTS + "sblack:fixture", "DELETE", 204, "fake")

    def test_public_is_read_only(self):
        request = SimpleNamespace(state=SimpleNamespace(), method="PUT")
        rid = "d" * 32
        api = Provider("fixture", "dummy", "read")
        with patch.object(access, "session", return_value=(api, "fake", time.time() + 600)), patch.object(
            access, "owns", return_value=True
        ), patch.object(
            api,
            "call",
            side_effect=[{"sharing_status": "published"}, {"resource_id": rid, "published": True}],
        ):
            with self.assertRaises(HTTPException):
                access.check(request, rid)
