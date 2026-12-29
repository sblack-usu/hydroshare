"""Exercise local groups and verify resource access against the live ACL."""

from acceptance import call, until
from uuid import uuid4

groups = "/api/groups"
call(groups, user=None, status=401)
alice = call("/api/session")[0]["id"]
bob = call("/api/session", user="bob")[0]["id"]
title = "Observers " + uuid4().hex[:9]
settings = {"description": "Field team", "privacy": "private"}
g = call(groups, "POST", dict(settings, name=title))[0]
gid = g["id"]
path = groups + "/" + str(gid)
req = path + "/requests"
me = path + "/members/" + str(alice)
other = path + "/members/" + str(bob)
assert g["role"] == "Owner"
call(path, user="bob", status=404)
assert all(x["id"] != gid for x in call(groups, user="bob")[0])
call(me, "DELETE", status=409)
call(me, "PUT", {"role": "Manager"}, status=409)
inv = call(req, "POST", {"invite": bob})[0]["pending"][0]
assert call(path, user="bob")[0]["members"] is None
decision = req + "/" + str(inv["id"])
call(decision, "POST", {"accept": True}, status=403)
call(decision, "POST", {"accept": False}, "bob", 204)
call(path, user="bob", status=404)
cfg = dict(settings, privacy="discoverable", requires_explanation=True)
call(path, "PUT", cfg)
assert call(path, user="bob")[0]["members"] is None
call(req, "POST", {}, "bob", 422)
request = call(req, "POST", {"explanation": "Survey lead"}, "bob")[0]["pending"][0]
call(req, "POST", {"explanation": "Survey lead"}, "bob", 409)
decision = req + "/" + str(request["id"])
call(decision, "POST", {"accept": True}, "bob", 403)
call(decision, "POST", {"accept": True}, status=204)
call(decision, "POST", {"accept": True}, status=404)
rid = call("/api/resources", "POST", {"name": title}, status=202)[0]["id"]
root = "/api/resources/" + rid
until(lambda: call(root + "/metadata")[0])
call(root + "/access/", "PUT", {"group_id": gid, "privilege": 3}, status=202)
call(root + "/metadata", user="bob")
for role in ["Member", "Manager"]:
    assert call(path, user="bob")[0]["role"] == role
    call(me, "DELETE", user="bob", status=403)
    call(other, "PUT", {"role": "Owner"}, "bob", 403)
    call(req, "POST", {"invite": alice}, "bob", 403)
    call(path, "PUT", cfg, "bob", 403)
    if role == "Member":
        call(other, "PUT", {"role": "Manager"}, status=204)
call(other, "DELETE", user="bob", status=204)
call(root + "/metadata", user="bob", status=403)
call(path, "PUT", dict(settings, privacy="public", auto_approve=True))
assert len(call(path, user="bob")[0]["members"]) == 1
assert call(req, "POST", {}, "bob")[0]["role"] == "Member"
call(root + "/metadata", user="bob")
call(other, "DELETE", status=204)
call(root + "/metadata", user="bob", status=403)
call(path, "PUT", settings)
inv = call(req, "POST", {"invite": bob})[0]["pending"][0]
call(req + "/" + str(inv["id"]), "POST", {"accept": True}, "bob", 204)
call(other, "PUT", {"role": "Owner"}, status=204)
call(me, "DELETE", status=204)
call(path, status=404)
call(other, "DELETE", user="bob", status=409)
print(
    "PASS privacy, invitations, requests, manager restrictions, sole owner, group-derived resource revocation"
)
