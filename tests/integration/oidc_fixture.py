import os
import sys
from repository_api.db import User, NATIVE
from django.contrib.auth.models import Group
from hs_access_control.models import GroupAccess, UserGroupPrivilege
from django.db import transaction

assert NATIVE and os.getenv("KC_SECRET")
password = sys.stdin.readline().strip()
assert len(password) >= 32
with transaction.atomic():
    legacy, created = User.objects.get_or_create(
        username="RiverPilot",
        defaults={
            "email": "pilot@river.example",
            "first_name": "River",
            "last_name": "Pilot",
        },
    )
    if created:
        legacy.set_password(password)
        legacy.save()
    assert legacy.check_password(password)
    assert legacy.email == "pilot@river.example"
    reserved, created = User.objects.get_or_create(
        username="ReservedPilot",
        defaults={
            "email": "reserved@river.example",
            "first_name": "Reserved",
            "last_name": "Pilot",
        },
    )
    if created:
        from secrets import token_urlsafe

        reserved.set_password(token_urlsafe(40))
        reserved.save()
    g, _ = Group.objects.get_or_create(name="River Observers")
    GroupAccess.objects.get_or_create(group=g)
    UserGroupPrivilege.objects.get_or_create(
        group=g, user=legacy, defaults=dict(privilege=1, grantor=legacy)
    )
    print("Legacy user", legacy.pk, "group", g.pk)
