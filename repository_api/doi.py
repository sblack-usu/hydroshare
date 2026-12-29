"""DataCite JSON:API deposits. Only the explicit test mode can open a socket."""

from datetime import datetime, timezone
import os
import re
from urllib.parse import urlsplit

import httpx

TEST_ENDPOINT = "https://api.test.datacite.org/dois"
MODE = os.getenv("DOI_MODE", "mock")
if MODE not in ("mock", "test"):
    raise ValueError("DOI_MODE must be mock or test")


class DepositError(Exception):
    """An unconfirmed deposit requires reconciliation before another request."""


def prepare(pk, doc, *, mode, settings, year):
    if mode == "mock":
        repository, password = "local", "mock"
        prefix, publisher, base = "10.0000", "Local demo", "https://repository.invalid"
        creator = doc.get("creator") or "Local demo author"
    elif mode == "test":
        repository, password, prefix, publisher, base = (
            settings.get("DATACITE_TEST_" + key, "").strip()
            for key in ("REPOSITORY", "PASSWORD", "PREFIX", "PUBLISHER", "LANDING")
        )
        creator = doc.get("creator")
        url = urlsplit(base)
        if (
            not all([repository, password, publisher, creator])
            or ":" in repository
            or not re.fullmatch(r"10\.[0-9]{4,9}", prefix)
            or url.scheme != "https"
            or not url.hostname
            or url.username
            or url.query
            or url.fragment
        ):
            raise ValueError(
                "Test repository, credentials, prefix, publisher, HTTPS landing base and creator required"
            )
    else:
        raise ValueError("Unsupported DOI mode")
    if isinstance(creator, list):
        creator = creator[0]["name"]
    suffix = "hs." + pk + "-test"
    attrs = {
        "doi": prefix + "/" + suffix,
        "prefix": prefix,
        "suffix": suffix,
        "url": base.rstrip("/") + "/#" + pk,
        "event": "publish",
        "creators": [{"name": creator}],
        "titles": [{"title": doc["name"]}],
        "publisher": {"name": publisher},
        "publicationYear": year,
        "subjects": [{"subject": kw} for kw in doc.get("keywords", []) if kw.strip()],
        "types": {"resourceTypeGeneral": "Dataset"},
        "schemaVersion": "http://datacite.org/schema/kernel-4",
    }
    if doc.get("description"):
        attrs["descriptions"] = [
            {"description": doc["description"], "descriptionType": "Abstract"}
        ]
    payload = {
        "data": {
            "type": "dois",
            "attributes": attrs,
            "relationships": {
                "client": {"data": {"type": "repositories", "id": repository}}
            },
        }
    }
    return payload, (repository, password)


def mock_response(request):
    import json

    attrs = json.loads(request.content)["data"]["attributes"]
    return httpx.Response(
        201,
        json={
            "data": {
                "type": "dois",
                "id": attrs["doi"],
                "attributes": {"doi": attrs["doi"], "state": "findable"},
            }
        },
    )


def deposit(payload, auth, *, transport):
    expected = payload["data"]["attributes"]["doi"]
    try:
        with httpx.Client(
            transport=transport, timeout=10, follow_redirects=False, trust_env=False
        ) as client:
            response = client.post(
                TEST_ENDPOINT,
                json=payload,
                auth=auth,
                headers={"Accept": "application/vnd.api+json"},
            )
            if response.status_code != 201:
                raise DepositError("Unexpected DataCite status")
            data = response.json()["data"]
            if (
                data["type"] != "dois"
                or data["id"] != expected
                or data["attributes"]["doi"] != expected
                or data["attributes"]["state"] != "findable"
            ):
                raise DepositError("Deposit not confirmed")
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise DepositError("Unconfirmed DataCite response") from exc
    return expected


def register(pk, doc):
    payload, auth = prepare(
        pk, doc, mode=MODE, settings=os.environ, year=datetime.now(timezone.utc).year
    )
    if MODE == "mock":
        deposit(payload, auth, transport=httpx.MockTransport(mock_response))
        return "mock:10.0000/" + pk
    return deposit(payload, auth, transport=None)
