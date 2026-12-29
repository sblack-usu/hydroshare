"""Verify every generic file checksum, then time one unbatched resource edit."""

from hashlib import sha256
from bench.run import db, GENERIC, http, name, observations, clock, wait, report

assert GENERIC and db.get("rid") and not db.llen("held") and not db.llen("extract")
root = "resources/" + db.get("rid").decode() + "/"
before = http(root + "metadata").json()
hashes = {p["name"]: p["sha256"] for p in before["hasPart"]}
assert len(hashes) == 5000
for i in range(5000):
    assert hashes[name(i)] == sha256(observations(i)).hexdigest()
for i in (0, 2499, 4999):
    assert http(root + "files/" + name(i)).content == observations(i)
report(verified_hashes=len(hashes), byte_downloads=3)
db.delete("hold")
target = db.llen("merges") + 1
current = http(root + "authored")
doc = current.json()
doc["description"] = "Daily streamflow observations from 25 basins"
start = clock()
http(root + "authored", "PUT", headers={"If-Match": current.headers["etag"]}, json=doc)
accepted = clock() - start
wait("merges", target)
elapsed = clock() - start
after = http(root + "metadata").json()
assert before["hs:generation"] != after["hs:generation"]
assert after["description"] == doc["description"]
assert hashes == {p["name"]: p["sha256"] for p in after["hasPart"]}
report(
    accepted_s=accepted,
    through_merge_s=elapsed,
    task_s=float(db.lindex("merges", -1)),
    failures=int(db.get("failures") or 0),
)
