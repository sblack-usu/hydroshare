"""Explicit beta-only client. Caller provides a preauthenticated HTTP session."""

import re
from contextlib import closing, contextmanager
from urllib.parse import quote

import boto3
from botocore.config import Config


class Beta:
    base = "https://beta.hydroshare.org"

    def __init__(self, session):
        self.session = session

    def call(self, method, path, expected=200, **kwargs):
        response = self.session.request(method, self.base + path, timeout=10, allow_redirects=False, **kwargs)
        if response.status_code != expected:
            raise PermissionError(f"Unexpected beta status {response.status_code}")
        return response.json() if expected != 204 else None

    def permission(self, rid):
        if not re.fullmatch("[a-f0-9]{32}", rid):
            raise ValueError("Invalid resource ID")
        if self.call("GET", "/hsapi/userInfo/").get("username") != "sblack":
            raise PermissionError("Wrong account")
        path = f"/hsapi2/resource/{rid}/permission/json/"
        return self.call("GET", path).get("permission", "none")

    @contextmanager
    def connection(self, rid, endpoint, region):
        # No inferred zone host. Only allow the beta origin until routing is verified.
        if endpoint != self.base or self.permission(rid) != "owner":
            raise PermissionError("Requires beta owner and confirmed endpoint")
        location = self.call("GET", f"/hsapi/resource/s3/{rid}/")
        prefix = location["prefix"]
        if not prefix.startswith(rid + "/") or ".." in prefix.split("/"):
            raise ValueError("Unverified resource prefix")
        path = "/hsapi/user/service/accounts/s3/"
        issued = self.call("POST", path, 201, json={"expiry": 1})
        key = issued["access_key"]
        try:
            if not key.startswith("sblack:") or not issued["expiry"]:
                raise PermissionError("Unexpected delegation")
            with closing(
                boto3.client(
                    "s3",
                    endpoint_url=endpoint,
                    region_name=region,
                    aws_access_key_id=key,
                    aws_secret_access_key=issued["secret_key"],
                    config=Config(
                        signature_version="s3v4",
                        s3={"addressing_style": "path"},
                        proxies={},
                        retries={"max_attempts": 0},
                    ),
                )
            ) as s3:
                yield BoundObject(self, s3, rid, location["bucket"], prefix)
        finally:
            self.call("DELETE", path + quote(key, safe=":"), 204)


class BoundObject:
    def __init__(self, api, s3, rid, bucket, prefix):
        self.api, self.s3, self.rid = api, s3, rid
        self.target = dict(Bucket=bucket, Key=prefix.rstrip("/") + "/.hsmetadata/user_metadata.json")

    def check(self, bucket, key):
        if self.target != dict(Bucket=bucket, Key=key):
            raise PermissionError("Outside fixture")
        if self.api.permission(self.rid) != "owner":
            raise PermissionError("Lost fixture ownership")

    def get_object(self, *, Bucket, Key):
        self.check(Bucket, Key)
        return self.s3.get_object(**self.target)

    def put_object(self, *, Bucket, Key, Body, **conditions):
        self.check(Bucket, Key)
        if conditions != {"IfNoneMatch": "*"} and not (
            set(conditions) == {"IfMatch"} and conditions["IfMatch"] not in ("", "*")
        ):
            raise ValueError("A condition is required")
        return self.s3.put_object(**self.target, Body=Body, **conditions)
