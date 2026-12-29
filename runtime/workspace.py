"""Local identities and explicit grants for the authenticated Vue pages."""

from django.contrib.auth.models import Group
from django.db.models import Q
from fastapi import Depends, HTTPException
from fastapi.responses import FileResponse
from db import User, Grant, GroupGrant, Resource, PC, privilege


def identity(user):
    return {
        "id": user.pk,
        "username": user.username,
        "name": user.get_full_name() or user.username,
    }


def groups_for(user):
    return Group.objects.filter(gaccess__active=True, g2ugp__user=user).distinct()


def routes(app, member, resource_for):
    @app.get("/my-resources/", include_in_schema=False)
    @app.get("/collaborate/", include_in_schema=False)
    def page():
        return FileResponse("/vue/index.html")

    @app.get("/api/resources/{pk}/sharing")
    def sharing(pk: str, user=Depends(member)):
        """Local names for access rows and eligible targets. Only owners manage published grants."""
        resource = resource_for(pk, user)
        level = privilege(user, resource)
        if resource.published and level != PC.OWNER:
            raise HTTPException(403, "Published access is public")
        groups = groups_for(user)
        if user.is_superuser:
            groups = Group.objects.filter(gaccess__active=True)
        shown = groups
        if level == PC.OWNER:
            grants = GroupGrant.objects.filter(resource=resource)
            shown = Group.objects.filter(
                Q(pk__in=groups) | Q(pk__in=grants.values("group_id"))
            )
        owner = (
            Grant.objects.filter(resource=resource, privilege=PC.OWNER)
            .order_by("pk")
            .first()
        )
        return {
            "current": user.pk,
            "role": PC.NAMES[level],
            "protected": owner.user_id if owner and level == PC.OWNER else None,
            "published": resource.published,
            "users": [
                identity(u)
                for u in User.objects.filter(is_active=True).exclude(username="visitor")
            ],
            "groups": list(shown.values("id", "name")),
            "eligible": list(groups.values_list("pk", flat=True)),
        }

    @app.get("/api/workspace")
    def workspace(user=Depends(member)):
        """Return only directly granted or active membership resources, excluding public-only matches.

        Clients fetch each canonical document through the authenticated metadata route.
        Membership lists are visible only within the caller's own active groups.
        """
        groups = groups_for(user)
        people = User.objects.filter(is_active=True).exclude(username="visitor")
        memberships = [
            {
                "id": g.pk,
                "name": g.name,
                "members": [
                    {"id": m.user_id, "role": PC.NAMES[m.privilege]}
                    for m in g.g2ugp.filter(user__is_active=True)
                ],
            }
            for g in groups
        ]
        resources = Resource.objects.filter(
            Q(r2urp__user=user) | Q(r2grp__group__in=groups)
        ).distinct()
        rows = []
        for resource in resources:
            level = privilege(user, resource)
            if level > PC.VIEW:
                continue
            direct = Grant.objects.filter(resource=resource)
            shared = GroupGrant.objects.filter(resource=resource, group__in=groups)
            if level != PC.OWNER:
                direct = direct.filter(user=user)
            rows.append(
                {
                    "id": resource.pk,
                    "role": PC.NAMES[level],
                    "published": resource.published,
                    "direct": [
                        {
                            "id": g.user_id,
                            "grantor": g.grantor_id,
                            "role": PC.NAMES[g.privilege],
                        }
                        for g in direct
                    ],
                    "groups": [
                        {"id": g.group_id, "role": PC.NAMES[g.privilege]}
                        for g in shared
                    ],
                }
            )
        return {
            "current": user.pk,
            "users": [identity(u) for u in people],
            "groups": memberships,
            "resources": rows,
        }
