import os
import hmac
import django
from django.conf import settings

NATIVE = os.getenv("HS_DATABASE") == "postgres"

settings.configure(
    INSTALLED_APPS=[
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "hs_access_control",
    ],
    DATABASES=(
        {
            "default": dict(
                ENGINE="django.db.backends.postgresql",
                HOST=os.getenv("PG_HOST", "postgres"),
                OPTIONS={
                    "sslmode": os.getenv("PG_SSLMODE", "prefer"),
                    "connect_timeout": 5,
                },
                NAME="repository",
                USER=os.getenv("PG_USER", "postgres"),
                PASSWORD=os.environ["PG_KEY"],
            )
        }
        if NATIVE
        else {
            "default": {
                "ENGINE": "django.db.backends.sqlite3",
                "NAME": "/db/repository.sqlite3",
                # One VM, one shared local file. Reserve the writer before ACL reads.
                "OPTIONS": (
                    {"transaction_mode": "IMMEDIATE", "timeout": 45}
                    if os.getenv("HS_GCS_SOCKET")
                    else {}
                ),
            }
        }
    ),
    SECRET_KEY=os.environ["SIGN_KEY"],
    DEFAULT_AUTO_FIELD="django.db.models.AutoField",
)
django.setup()
from django.contrib.auth.models import User  # noqa: E402
from hs_access_control.models import (  # noqa: E402
    GroupResourcePrivilege as GroupGrant,
    BaseResource as Resource,
    PrivilegeCodes as PC,
    UserResourcePrivilege as Grant,
)


def signing_key(key):
    return hmac.digest(settings.SECRET_KEY.encode(), key.encode(), "sha256").hex()


def resources():
    if NATIVE:
        from django.db.models import Count

        ambiguous = (
            Resource.objects.values("short_id")
            .annotate(total=Count("pk"))
            .filter(total__gt=1)
        )
        return (
            Resource.objects.select_related("raccess")
            .filter(raccess__active=True)
            .exclude(short_id__in=ambiguous.values("short_id"))
        )
    return Resource.objects.all()


def lookup(short_id, lock=False):
    # Historical short_id is indexed but not unique. Never choose an arbitrary grant set.
    rows = resources().filter(short_id=short_id)
    if lock and NATIVE:
        rows = rows.select_for_update()
    found = list(rows[:2])
    return found[0] if len(found) == 1 else None


def local_user(name):
    if NATIVE and name == "visitor":
        return User(pk=-1, username="visitor", is_active=True)
    return User.objects.filter(username=name, is_active=True).first()


def frozen(resource):
    return (
        resource.published
        or bool(resource.doi)
        or (NATIVE and resource.raccess.immutable)
    )


def privilege(user, resource):
    if (
        not resource
        or (user and not user.is_active)
        or (NATIVE and not resource.raccess.active)
    ):
        return PC.NONE
    level = (
        Grant.get_privilege(user=user, resource=resource)
        if user and user.pk != -1
        else PC.NONE
    )
    if user and user.is_active and user.is_superuser:
        return PC.OWNER
    if user and user.pk != -1 and level > PC.CHANGE:
        group_level = (
            GroupGrant.objects.filter(
                resource=resource, group__gaccess__active=True, group__g2ugp__user=user
            )
            .order_by("privilege")
            .values_list("privilege", flat=True)
            .first()
        )
        level = min(level, group_level or PC.NONE)
    if NATIVE:
        flags = resource.raccess
        if flags.public or flags.allow_private_sharing:
            level = min(level, PC.VIEW)
        if (flags.published or flags.immutable) and level == PC.CHANGE:
            level = PC.VIEW
        return level
    if resource.published and level != PC.OWNER:
        return PC.VIEW
    return level


__all__ = ["User", "Resource", "PC", "Grant", "signing_key", "privilege"]
