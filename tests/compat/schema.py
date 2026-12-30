"""Allow only CREATE TABLE and in-scope constraints from the pinned historical DDL."""

import re
import sys

ddl = sys.stdin.read()
tables = {"auth_group", "auth_user", "pages_page", "hs_core_genericresource"} | {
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
