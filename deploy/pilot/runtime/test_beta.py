"""Run python -m unittest test_beta in the API container. No external calls."""

from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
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
        request = SimpleNamespace(cookies={}, state=SimpleNamespace())
        with patch.object(access, "provider", return_value=api), patch.object(
            access, "beta_rid", rid
        ), patch.object(api, "call") as call:
            query = parse_qs(urlsplit(access.login().headers["location"]).query)
            state = query["state"][0]
            request.cookies["compose_state"] = state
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
            self.assertEqual(reply.headers["location"], "/resource-v2/" + rid)
            with self.assertRaises(HTTPException):
                access.callback(request, state, "fixture")
            session = next(iter(access.sessions))
            request.cookies["compose_login"] = session
            self.assertLessEqual(access.sessions[session][1] - time.time(), 900)
            call.side_effect = [
                {"username": "sblack"},
                {"permission": "owner"},
                {"sharing_status": "private"},
                dict(resource_id=rid, public=False, published=False, immutable=False, discoverable=False),
                dict(
                    prefix=rid + "/data/contents/",
                    zone="hydroshare",
                    bucket=access.zones["beta"]["bucket_name"],
                ),
            ]
            access.check(request)
            call.side_effect = [{"username": "sblack"}, {"permission": "view"}]
            with self.assertRaises(HTTPException):
                access.check(request)
            access.logout(request)
            with self.assertRaises(HTTPException):
                access.check(request)
