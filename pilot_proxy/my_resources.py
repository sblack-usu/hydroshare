"""Read-only, uncached beta listing. Never follow pagination URLs or render upstream HTML."""

import re
import time

from beta_login import INFO, require

SIZE = 10
ID = re.compile("[0-9a-f]{32}")


def listing(api, token, deadline, params, designated, *, host=None):
    page = int(params.get("page", ["1"])[0])
    category = params.get("category", ["owned"])[0]
    term = params.get("term", [""])[0].strip()
    require(0 < page <= 100000 and category == "owned" and len(term) <= 100)
    require(time.time() < deadline)
    user = api.call(INFO, token=token)
    require(user["username"] == "sblack")
    selected = params.get("selected", [""])[0]
    require(not selected or ID.fullmatch(selected))
    query = dict(page=page, count=SIZE, owner=user["username"])
    if term:
        query["full_text_search"] = term
    result = api.call("/hsapi/resource/", token=token, params=query)
    rows = [
        (r["resource_id"], r["resource_title"])
        for r in result["results"]
        if not selected or r["resource_id"] == selected
    ]
    more = bool(result.get("next")) and not selected
    require(len(rows) <= SIZE)

    def checked(pair):
        rid, title = pair
        require(ID.fullmatch(rid) and time.time() < deadline)
        if host is not None and not selected:
            # decorate checks ownership with status and sysmeta in one round.
            return dict(id=rid, title=title[:300], role="owner", pilot=rid == designated)
        role = api.call("/hsapi2/resource/" + rid + "/permission/json/", token=token)["permission"]
        if role != "owner":
            return
        row = dict(id=rid, title=title[:300], role=role, pilot=rid == designated)
        if selected:
            status = api.call("/hsapi2/resource/" + rid + "/sharing_status/json/", token=token)[
                "sharing_status"
            ]
            row["status"] = (
                status if status in ("private", "public", "published", "discoverable") else "Unknown"
            )
            require(
                api.call("/hsapi2/resource/" + rid + "/permission/json/", token=token)["permission"]
                == "owner"
            )
        return row

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        visible = [row for row in pool.map(checked, rows) if row]
    require(time.time() < deadline)
    if host is not None:
        from owned import decorate

        decorate(host, token, deadline, visible)
    return dict(rows=visible, more=more)
