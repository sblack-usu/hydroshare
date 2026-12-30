"""Allow only CREATE TABLE and in-scope constraints from the pinned historical DDL."""

import re
import sys

ddl = sys.stdin.read()
tables = {
    "auth_group_permissions",
    "auth_user_groups",
    "auth_group",
    "auth_user",
    "pages_page",
    "hs_core_genericresource",
} | {
    "hs_access_control_" + name
    for name in (
        "groupaccess",
        "resourceaccess",
        "groupmembershiprequest",
        "usergroupprivilege",
        "userresourceprivilege",
        "groupresourceprivilege",
    )
}
print("CREATE EXTENSION hstore;")
for table in sorted(tables):
    match = re.search(rf"^CREATE TABLE public\.{table} \([^;]+?^\);", ddl, re.M)
    assert match, table
    print(match[0])
for fk in (False, True):
    for match in re.finditer(
        r"^ALTER TABLE ONLY public\.(\w+)\n    ADD CONSTRAINT [^;]+;", ddl, re.M
    ):
        ref = re.search(r"REFERENCES public\.(\w+)", match[0])
        if match[1] in tables and bool(ref) == fk and (not ref or ref[1] in tables):
            print(match[0])

# Fresh installs also need the original ID generators and lookup indexes.
for table in sorted(tables - {"hs_core_genericresource"}):
    seq = table + "_id_seq"
    assert f"CREATE SEQUENCE public.{seq}" in ddl
    print(f"CREATE SEQUENCE public.{seq} AS integer OWNED BY public.{table}.id;")
    print(
        f"ALTER TABLE ONLY public.{table} ALTER COLUMN id SET DEFAULT nextval('public.{seq}'::regclass);"
    )
for m in re.finditer(r"^CREATE INDEX [^;]+? ON public\.(\w+) [^;]+;", ddl, re.M):
    if m[1] in tables:
        print(m[0])
