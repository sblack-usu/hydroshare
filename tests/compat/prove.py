"""Run on the isolated PostgreSQL proof only. Use a fresh disposable project."""

import os
from uuid import uuid4
from hashlib import sha256
from repository_api.db import User, NATIVE, lookup, privilege, local_user
from repository_api.routers.discovery import visible
from repository_api.native import allocate
from django.db import connection, transaction
from django.contrib.auth.hashers import make_password
from hs_access_control.models import GroupAccess, GroupMembershipRequest
from repository_api import doi
import httpx

assert NATIVE and os.environ["NATIVE_FIXTURE"] == "isolated-76" and doi.MODE == "mock"
assert (
    connection.settings_dict["HOST"] == "postgres"
    and connection.settings_dict["NAME"] == "repository"
)


def sql(query):
    with connection.cursor() as c:
        c.execute(query)
        return c.fetchall() if c.description else []


def checksum(original=None):
    keys = {}
    digest = sha256()
    for (table,) in sql(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"
    ):
        rows = sql(f'SELECT * FROM public."{table}" ORDER BY 1')
        if original is not None:
            rows = [r for r in rows if r[0] in original[table]]
        keys[table] = {r[0] for r in rows}
        digest.update(repr(rows).encode())
    return digest.hexdigest(), keys


assert not sql("SELECT 1 FROM pg_views WHERE schemaname='public'")
assert len(sql("SELECT 1 FROM pg_tables WHERE schemaname='public'")) == 12
assert not sql("SELECT 1 FROM auth_user WHERE id BETWEEN 11 AND 17")
sql("""
INSERT INTO auth_user SELECT n,'!',NULL,n=16,'u'||n,'','','',false,n<>17,now()
FROM generate_series(11,17) n;
INSERT INTO auth_group VALUES (21,'river'),(22,'inactive');
INSERT INTO hs_access_control_groupaccess
 SELECT n,true,true,false,true,n,now(),'description',NULL,NULL,false,true FROM generate_series(21,22) n;
UPDATE hs_access_control_groupaccess SET active=false WHERE group_id=22;
INSERT INTO hs_access_control_usergroupprivilege VALUES
 (801,3,now(),11,21,13),(802,3,now(),11,22,14),(803,3,now(),11,21,12);
INSERT INTO hs_access_control_groupmembershiprequest VALUES(801,now(),21,NULL,15,false,'join');
INSERT INTO pages_page(id,keywords_string,site_id,title,slug,description,gen_description,
 status,in_sitemap,login_required)
 SELECT n,'',1,'fixture',md5(n::text),'',false,2,true,false FROM generate_series(701,705) n;
INSERT INTO hs_core_genericresource(page_ptr_id,comments_count,rating_count,rating_sum,rating_average,content,
 short_id,doi,creator_id,last_changed_by_id,user_id,resource_type,extra_metadata,resource_federation_path,
 extra_data,download_count,view_count)
 SELECT id,0,0,0,0,'',slug,CASE WHEN id=704 THEN '10.0000/'||repeat('a',90) ELSE '' END,
 11,11,11,'CompositeResource','','','',0,0 FROM pages_page WHERE id BETWEEN 701 AND 705;
INSERT INTO hs_access_control_resourceaccess
 SELECT id,true,id=703,id IN (702,704),true,id=704,id IN (704,705),id,false,false
 FROM pages_page WHERE id BETWEEN 701 AND 705;
INSERT INTO hs_access_control_userresourceprivilege
 SELECT id,1,now(),11,id,11,false FROM pages_page WHERE id BETWEEN 701 AND 705;
INSERT INTO hs_access_control_userresourceprivilege VALUES(801,3,now(),11,701,12,true),(802,2,now(),11,701,15,false);
INSERT INTO hs_access_control_groupresourceprivilege
 SELECT id,2,now(),11,21,id,false FROM pages_page WHERE id BETWEEN 701 AND 705;
INSERT INTO hs_access_control_groupresourceprivilege VALUES (801,2,now(),11,22,701,false);
""")

with connection.cursor() as c:
    c.execute(
        "UPDATE auth_user SET password=%s WHERE id BETWEEN 11 AND 17",
        [make_password("fixture", hasher="pbkdf2_sha256")],
    )
ids = dict(
    sql(
        "SELECT page_ptr_id,short_id FROM hs_core_genericresource WHERE page_ptr_id BETWEEN 701 AND 705"
    )
)
assert len(ids) == 5
assert GroupAccess.objects.get(group_id=21).requires_explanation
assert GroupMembershipRequest.objects.get(pk=801).request_from_id == 15
before = checksum()
guest = local_user("visitor")
assert lookup(ids[704]).doi == "10.0000/" + "a" * 90
assert lookup(ids[704]).published
assert set(visible(guest)).intersection(ids.values()) == {
    ids[i] for i in [702, 703, 704]
}
assert privilege(User.objects.get(pk=17), lookup(ids[701])) == 4


def path(i):
    return "/api/resources/" + ids[i]


def login(i):
    return (f"u{i}", "fixture")


with httpx.Client(base_url="http://127.0.0.1:8000", timeout=15) as client:

    def permission(i, u=None):
        return client.get(path(i) + "/permission", auth=login(u) if u else None).json()[
            "permission"
        ]

    assert [permission(701, n) for n in range(11, 17)] == [
        "owner",
        "edit",
        "edit",
        "none",
        "edit",
        "owner",
    ]
    assert [permission(i) for i in range(701, 706)] == [
        "none",
        "view",
        "none",
        "view",
        "none",
    ]
    assert permission(705, 13) == "view"
    assert client.post(path(705) + "/publish", auth=login(11)).status_code == 409
    assert (
        client.put(
            path(705) + "/files/test.txt",
            auth=login(11),
            content=b"no",
            headers={"Content-Type": "application/octet-stream"},
        ).status_code
        == 403
    )
    assert checksum() == before
    for level, want in [("view", "view"), ("none", "none")]:
        response = client.post(
            path(701) + "/share/" + level + "/user/14/", auth=login(11)
        )
        assert response.status_code == 204, response.text
        assert permission(701, 14) == want
    assert checksum() == before
    print(
        "PASS 12 native tables, no views, owner/direct/group/overlap/inactive/superuser, visibility and freeze, "
        "DOI, share and revoke",
        before[0],
    )
    result = client.post(
        "/api/resources", json={"name": "Native identity"}, auth=login(11)
    )
    assert result.status_code == 202, result.text
    rid = result.json()["id"]
    resource = lookup(rid)
    assert resource.pk == resource.page_ptr.pk == resource.raccess.resource_id
    assert resource.r2urp.get().user_id == 11 and resource.creator_id == 11
    import time

    root = "/api/resources/" + rid
    for _ in range(60):
        if client.get(root + "/metadata", auth=login(11)).status_code == 200:
            break
        time.sleep(1)
    deposit = client.post(root + "/publish", auth=login(11))
    assert deposit.status_code == 202, deposit.text
    final = lookup(rid)
    assert (
        final.doi == deposit.json()["doi"]
        and final.published
        and final.raccess.immutable
        and final.raccess.public
    )
    assert client.get(root + "/metadata").status_code == 200
    assert checksum(before[1]) == before
    print(
        "PASS native create, signed storage, mock publication, public read",
        rid,
        final.pk,
    )

# Simulate later required fields in an isolated transaction. No fixture DDL persists.

with transaction.atomic():
    sql("""
    ALTER TABLE hs_core_genericresource ADD COLUMN cached_metadata jsonb NOT NULL DEFAULT '{}',
        ADD COLUMN spam_allowlisted boolean NOT NULL DEFAULT false, ADD COLUMN quota_holder_id integer;
    ALTER TABLE hs_core_genericresource ALTER COLUMN cached_metadata DROP DEFAULT,
        ALTER COLUMN spam_allowlisted DROP DEFAULT;
    ALTER TABLE hs_access_control_resourceaccess ADD COLUMN review_pending boolean NOT NULL DEFAULT false;
    ALTER TABLE hs_access_control_resourceaccess ALTER COLUMN review_pending DROP DEFAULT;
    """)
    row = allocate(uuid4().hex, User.objects.get(pk=11))
    assert sql(
        f"SELECT quota_holder_id FROM hs_core_genericresource WHERE page_ptr_id={row.pk}"
    ) == [(11,)]
    assert sql(
        f"SELECT review_pending FROM hs_access_control_resourceaccess WHERE resource_id={row.pk}"
    ) == [(False,)]
    sql(
        "UPDATE hs_access_control_resourceaccess SET active=false WHERE resource_id=701"
    )
    assert lookup(ids[701]) is None and ids[701] not in visible(User.objects.get(pk=11))
    sql(
        "UPDATE hs_access_control_resourceaccess SET allow_private_sharing=true WHERE resource_id=705"
    )
    assert privilege(guest, lookup(ids[705])) == 3 and ids[705] not in visible(guest)
    sql("UPDATE hs_core_genericresource SET short_id=md5('701') WHERE page_ptr_id=702")
    assert lookup(ids[701]) is None and ids[701] not in visible(guest)
    transaction.set_rollback(True)
assert checksum(before[1]) == before
print(
    "PASS additional required fields, inactive, private links, ambiguity, original rows unchanged"
)
