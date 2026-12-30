"""Cloud checkpoint only. No sample identities or group grants."""

import json
import re
from pathlib import Path

from django.db import transaction
from repository_api.db import User


@transaction.atomic
def provision(path):
    users = json.loads(Path(path).read_text())
    if (
        not isinstance(users, dict)
        or not users
        or any(
            not re.fullmatch("[a-z][a-z0-9_-]{1,49}", name)
            or name in {"visitor", "asdf", "alice", "bob"}
            or not isinstance(password, str)
            or len(password) < 24
            for name, password in users.items()
        )
        or len(set(users.values())) != len(users)
    ):
        raise ValueError("Provide named users with distinct random passwords")
    if User.objects.filter(username__in=["asdf", "alice", "bob"]).exists():
        raise ValueError("Refusing a demo volume")
    visitor, _ = User.objects.get_or_create(username="visitor")
    if visitor.has_usable_password():
        visitor.set_unusable_password()
        visitor.save()
    User.objects.exclude(username__in=[*users, "visitor"]).exclude(
        password__startswith="!oidc:"
    ).update(is_active=False)
    for username, password in users.items():
        user, _ = User.objects.get_or_create(username=username)
        if user.is_superuser or user.is_staff:
            raise ValueError("Checkpoint accounts must be unprivileged")
        user.is_active = True
        if not user.check_password(password):
            user.set_password(password)
        user.save()
