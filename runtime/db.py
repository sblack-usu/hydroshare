import os
import hmac
import django
from django.conf import settings

settings.configure(
    INSTALLED_APPS=[
        "django.contrib.auth",
        "django.contrib.contenttypes",
        "hs_access_control",
    ],
    DATABASES={
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": "/db/repository.sqlite3",
        }
    },
    SECRET_KEY=os.environ["SIGN_KEY"],
    DEFAULT_AUTO_FIELD="django.db.models.AutoField",
)
django.setup()
from django.contrib.auth.models import User  # noqa: E402
from hs_access_control.models import (  # noqa: E402
    BaseResource as Resource,
    PrivilegeCodes as PC,
    UserResourcePrivilege as Grant,
)


def signing_key(key):
    return hmac.digest(settings.SECRET_KEY.encode(), key.encode(), "sha256").hex()


def privilege(user, resource):
    level = Grant.get_privilege(user=user, resource=resource) if user else PC.NONE
    return min(level, PC.VIEW) if resource.published else level


__all__ = ["User", "Resource", "PC", "Grant", "signing_key", "privilege"]
