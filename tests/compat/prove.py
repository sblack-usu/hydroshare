"""Read historical PostgreSQL rows with the real standalone ORM. Only test DB wiring changes."""

from unittest.mock import patch
from django.conf import settings
from django.db import connection, DatabaseError
from hashlib import sha256


def configure(self, **kwargs):
    kwargs["DATABASES"] = {
        "default": dict(
            ENGINE="django.db.backends.postgresql",
            NAME="postgres",
            HOST="127.0.0.1",
            USER="postgres",
        )
    }
    original(**kwargs)


original = settings.configure
with patch.object(type(settings), "configure", configure):
    from repository_api.db import Resource, User, privilege, Grant
    from hs_access_control.models import GroupAccess, GroupMembershipRequest

acl = "hs_access_control_"


def sql(query):
    with connection.cursor() as c:
        c.execute(query)
        return c.fetchall() if c.description else []


def checksum():
    digest = sha256()
    for (table,) in sql(
        "SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY 1"
    ):
        digest.update(repr(sql(f'SELECT * FROM public."{table}" ORDER BY 1')).encode())
    return digest.hexdigest()


def rejected(fn, code):
    try:
        fn()
    except DatabaseError as error:
        assert error.__cause__.sqlstate == code, error
        return
    raise AssertionError("Expected PostgreSQL " + code)


sql("""
INSERT INTO auth_user SELECT n,'!',NULL,n=16,'u'||n,'','','',false,n<>17,now()
FROM generate_series(11,17) n;
INSERT INTO auth_group VALUES (21,'river'),(22,'inactive');
INSERT INTO hs_access_control_groupaccess
 SELECT n,true,true,false,true,n,now(),'description',NULL,NULL,false,true FROM generate_series(21,22) n;
UPDATE hs_access_control_groupaccess SET active=false WHERE group_id=22;
INSERT INTO hs_access_control_usergroupprivilege VALUES
 (1,3,now(),11,21,13),(2,3,now(),11,22,14),(3,3,now(),11,21,12);
INSERT INTO hs_access_control_groupmembershiprequest VALUES(1,now(),21,NULL,15,false,'join');
INSERT INTO pages_page(id,keywords_string,site_id,title,slug,description,gen_description,
 status,in_sitemap,login_required)
 SELECT n,'',1,'fixture',md5(n::text),'',false,2,true,false FROM generate_series(701,705) n;
INSERT INTO hs_core_genericresource(page_ptr_id,comments_count,rating_count,rating_sum,rating_average,content,
 short_id,doi,creator_id,last_changed_by_id,user_id,resource_type,extra_metadata,resource_federation_path,
 extra_data,download_count,view_count)
 SELECT id,0,0,0,0,'',slug,CASE WHEN id=704 THEN '10.0000/'||repeat('a',90) ELSE '' END,
 11,11,11,'CompositeResource','','','',0,0 FROM pages_page;
INSERT INTO hs_access_control_resourceaccess
 SELECT id,true,id=703,id IN (702,704),true,id=704,id IN (704,705),id,false,false FROM pages_page;
INSERT INTO hs_access_control_userresourceprivilege
 SELECT id,1,now(),11,id,11,false FROM pages_page;
INSERT INTO hs_access_control_userresourceprivilege VALUES(1,3,now(),11,701,12,true),(2,2,now(),11,701,15,false);
INSERT INTO hs_access_control_groupresourceprivilege
 SELECT id,2,now(),11,21,id,false FROM pages_page;
INSERT INTO hs_access_control_groupresourceprivilege VALUES (1,2,now(),11,22,701,false);
""")
before = checksum()
ids = dict(sql("SELECT page_ptr_id,short_id FROM hs_core_genericresource"))
users = User.objects.in_bulk()
assert len(users) == 7 and not users[17].is_active and users[16].is_superuser
assert GroupAccess.objects.get(group_id=21).requires_explanation
assert GroupMembershipRequest.objects.get().request_from_id == 15
rejected(lambda: Resource.objects.get(pk=ids[701]), "42P01")
rejected(lambda: Grant.objects.filter(resource_id=ids[701]).count(), "22P02")
print("PASS direct schema mismatch: missing model table and integer FK vs short ID")
sql("""
CREATE SCHEMA bridge;
SET search_path TO bridge,public;
CREATE VIEW hs_access_control_baseresource AS
 SELECT b.short_id,b.doi,r.published FROM public.hs_core_genericresource b
 JOIN public.hs_access_control_resourceaccess r ON r.resource_id=b.page_ptr_id;
""")
for kind in ("user", "group"):
    table = acl + kind + "resourceprivilege"
    sql(f"""CREATE VIEW {table} AS SELECT p.id,p.privilege,p.start,p.grantor_id,
        p.{kind}_id,b.short_id AS resource_id FROM public.{table} p
        JOIN public.hs_core_genericresource b ON p.resource_id=b.page_ptr_id""")
sql("SET default_transaction_read_only=on")
resources = {n: Resource.objects.get(pk=rid) for n, rid in ids.items()}
assert resources[704].published and resources[704].doi == "10.0000/" + "a" * 90
assert Resource._meta.get_field("doi").max_length == 80
assert [privilege(users[n], resources[701]) for n in range(11, 17)] == [
    1,
    2,
    2,
    4,
    2,
    1,
]
assert privilege(users[11], resources[704]) == 1
assert privilege(users[13], resources[704]) == 3
print(
    "PASS owner, stronger active group over direct view, group, inactive group, direct edit, admin, published and DOI"
)
# Independent reference for these cases from upstream can_view_resource, DiscoverableResourceManager,
# and get_effective_{user,group}_privilege. No private links, agreements or communities in fixture.
for n, public, discoverable, published, immutable in sql(
    "SELECT resource_id,public,discoverable,published,immutable FROM hs_access_control_resourceaccess"
):
    outsider = privilege(users[14], resources[n])
    assert (outsider == 3) == published
    assert (public and outsider == 4) == (n == 702)
    assert ((public or discoverable) and outsider == 4) == (n in (702, 703))
    assert (immutable and privilege(users[13], resources[n]) == 2) == (n == 705)
assert checksum() == before
print(
    "PASS reproduced public, discoverable-only and unpublished immutable gaps. Unchanged source SHA256",
    before,
)
