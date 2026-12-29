"""Read-only, uncached beta listing. Never follow pagination URLs or render upstream HTML."""

import re
import time

from beta_login import INFO, require

SIZE = 10
ID = re.compile("[0-9a-f]{32}")


def listing(api, token, deadline, page, term, *, eligibility=None):
    require(0 < page <= 100000 and len(term) <= 100)
    require(time.time() < deadline)
    user = api.call(INFO, token=token)
    require(user["username"] == "sblack")
    query = dict(page=page, count=SIZE, owner=user["username"])
    if term:
        query["full_text_search"] = term
    result = api.call("/hsapi/resource/", token=token, params=query)
    rows = [(r["resource_id"], r["resource_title"]) for r in result["results"]]
    more = bool(result.get("next"))
    require(len(rows) <= SIZE)

    def checked(pair):
        rid, title = pair
        require(ID.fullmatch(rid) and time.time() < deadline)
        role = api.call("/hsapi2/resource/" + rid + "/permission/json/", token=token)["permission"]
        if role != "owner":
            return
        item = dict(id=rid, title=title[:300])
        if eligibility:
            try:
                item["eligible"] = eligibility(api, token, deadline, rid)
                if not item["eligible"]:
                    item["reason"] = "Requires a private, editable resource"
            except Exception:
                item.update(eligible=False, reason="Cannot verify eligibility")
        return item

    from concurrent.futures import ThreadPoolExecutor

    with ThreadPoolExecutor(max_workers=8) as pool:
        visible = [row for row in pool.map(checked, rows) if row]
    require(time.time() < deadline)
    return dict(rows=visible, more=more)
