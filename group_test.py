"""Exercise the two legacy sharing paths against a fresh local demo."""

from uuid import uuid4
from acceptance import call, until


def run():
    assert call("/api/config")[0]["doiMode"] == "mock"
    paths = call("/openapi.json")[0]["paths"]
    assert "post" in paths["/hsapi/resource/{pk}/share/{privilege}/group/{group_id}/"]
    name = "Group" + uuid4().hex
    rid = call(
        "/api/resources", "POST", {"name": name, "creator": "Demo Author"}, status=202
    )[0]["id"]
    base = "/hsapi/resource/" + rid + "/"
    acl = base + "access/"
    root = "/api/resources/" + rid
    perm = "/hsapi2/resource/" + rid + "/permission/json/"
    search = "/api/discover?q=" + name
    file = root + "/files/example.txt"

    def level(expected):
        assert call(perm, user="bob")[0] == {"permission": expected}

    def share(level, group="researchers", status=204, user="alice"):
        call(
            base + "share/" + level + "/group/" + group + "/",
            "POST",
            user=user,
            status=status,
        )

    def grant(subject, value, status=202, user="alice"):
        call(acl, "PUT", {**subject, "privilege": value}, user=user, status=status)

    level("none")
    grant({"user_id": "bob", "group_id": "researchers"}, 3, 400)
    grant({}, 2, 400)
    grant({"group_id": "missing"}, 2, 404)
    grant({"group_id": "researchers"}, 1, 400)
    share("owner", status=400)
    share("view", "bob-team", 403)
    share("view", "alice-team")
    share("view")
    level("view")
    visible = call(acl, user="bob")[0]
    assert not visible["users"] and len(visible["groups"]) == 1
    assert len(call(acl)[0]["groups"]) == 2
    group = visible["groups"][0]
    assert group["privilege"] == "View" and group["resource"] == rid
    gid = group["group"]
    until(lambda: call(search, user="bob")[0])
    call(file, "PUT", b"data", "bob", 403)
    grant({"group_id": gid}, 2, 403, "bob")
    grant({"group_id": gid}, 2)
    level("edit")
    grant({"user_id": "bob"}, 2, 403, "bob")
    call(file, "PUT", b"data", "bob", 202)
    share("none", status=403, user="bob")
    share("none", "alice-team")
    call(root + "/publish", "POST", user="bob", status=403)
    grant({"user_id": "BOB"}, 3)
    level("edit")
    call(acl + "?group_id=" + str(gid) + "&user_id=bob", "DELETE", status=400)
    call(acl + "?group_id=" + str(gid), "DELETE", status=202)
    level("view")
    assert call(file, user="bob")[0] == b"data"
    call(acl + "?user_id=bob", "DELETE", status=202)
    level("none")
    assert not call(search, user="bob")[0]
    call(file, user="bob", status=403)
    share("edit", str(gid))
    share("none")
    level("none")
    share("edit")
    until(lambda: call(root + "/metadata")[0]["hasPart"])
    for _ in range(2):
        assert (
            call(root + "/publish", "POST", status=202)[0]["doi"]
            == "mock:10.0000/" + rid
        )
    level("view")
    for user in ("alice", "bob"):
        call(file + "2", "PUT", b"data", user, 403)
    assert call(file, user=None)[0] == b"data"
    print(
        "PASS group ACL, direct precedence, current search, S3, publication and lock",
        rid,
    )


if __name__ == "__main__":
    run()
