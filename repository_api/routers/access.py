from typing import Literal

from django.contrib.auth.models import Group
from django.db import transaction
from fastapi import APIRouter, Depends, HTTPException

from hs_access_control.models import GroupResourcePrivilege as GroupGrant
from repository_api.db import PC, Grant, NATIVE, lookup, User, privilege
from repository_api.dependencies import current, member, resource_for
from repository_api.models.access import ACL, Change, EffectivePermission, Success
from repository_api.routers import workspace

router = APIRouter()

ROOT = "/api/resources/{pk}/"
ACCESS = ROOT + "access/"


ACL_ERRORS = {
    400: {
        "description": "Invalid target combination, group ownership or protected grant"
    },
    404: {"description": "Unknown user or group"},
    401: {"description": "Sign in with a local account"},
    403: {"description": "Insufficient resource privilege"},
}


@router.get(
    ACCESS, response_model=ACL, response_model_exclude_none=True, responses=ACL_ERRORS
)
def access(pk: str, include_targets: bool = False, user=Depends(member)):
    """Owners see all grants. Other readers see their direct grant and their groups.

    include_targets supplies local names and eligible sharing targets for Manage Access.
    """
    resource = resource_for(pk, user)
    grants = Grant.objects.filter(resource=resource)
    groups = GroupGrant.objects.filter(resource=resource)
    if privilege(user, resource) != PC.OWNER:
        groups = groups.filter(group__g2ugp__user=user, group__gaccess__active=True)
        grants = grants.filter(user=user)
    return {
        "targets": workspace.sharing(resource, user) if include_targets else None,
        "groups": [
            dict(
                id=g.pk,
                group=g.group_id,
                resource=pk,
                grantor=g.grantor_id,
                privilege=PC.NAMES[g.privilege],
            )
            for g in groups
        ],
        "users": [
            dict(
                id=g.pk,
                user=g.user_id,
                resource=pk,
                grantor=g.grantor_id,
                privilege=PC.NAMES[g.privilege],
            )
            for g in grants
        ],
    }


def principal(user_id, group_id, user, resource):
    if (user_id is None) == (group_id is None):
        raise HTTPException(400, "Specify exactly one of user_id and group_id")
    name = str(group_id if group_id is not None else user_id)
    if not name.strip() or (name.isdecimal() and len(name) > 10):
        raise HTTPException(400, "Invalid subject")
    if group_id is not None:
        groups = Group.objects.filter(gaccess__active=True)
        if not user.is_superuser:
            from django.db.models import Q

            from repository_api.routers.groups import visible

            # A resource owner must be able to revoke a prior grant after leaving.
            prior = GroupGrant.objects.filter(resource=resource).values("group_id")
            groups = groups.filter(Q(pk__in=visible(user)) | Q(pk__in=prior))
        target = groups.filter(name=name).first()
        if not target and name.isdecimal():
            target = groups.filter(pk=int(name)).first()
    else:
        users = User.objects.filter(is_active=True).exclude(username="visitor")
        if name.isdecimal():
            target = users.filter(pk=int(name)).first()
        else:
            target = users.filter(username__iexact=name).first()
            if not target:
                matches = list(users.filter(email__iexact=name)[:2])
                target = matches[0] if len(matches) == 1 else None
    if not target:
        raise HTTPException(404, "Local user or active group not found")
    return target


@transaction.atomic
def change(pk, user, level, user_id=None, group_id=None, via_access=False):
    resource = resource_for(pk, user, PC.CHANGE if via_access else PC.VIEW, lock=True)
    actor = privilege(user, resource)
    target = principal(user_id, group_id, user, resource)
    if group_id is not None:
        if level == PC.OWNER:
            raise HTTPException(400, "Groups cannot own resources")
        if level != PC.NONE and not (
            user.is_superuser or target.g2ugp.filter(user=user).exists()
        ):
            raise HTTPException(403, "Join the group before sharing")
        model = GroupGrant
        lookup = {"group": target, "resource": resource}
    else:
        model = Grant
        lookup = {"user": target, "resource": resource}
    previous = model.get_privilege(**lookup)
    if actor != PC.OWNER:
        if (
            resource.published
            or (NATIVE and not resource.raccess.shareable)
            or (target == user and level < previous)
            or actor > level
            or (level >= previous and target != user)
        ):
            raise HTTPException(403, "Insufficient sharing privilege")
        if level == PC.NONE and target != user:
            raise HTTPException(403, "Only owners can revoke other grants")
    if previous == PC.OWNER and level != PC.OWNER:
        owners = Grant.objects.filter(resource=resource, privilege=PC.OWNER)
        if owners.count() == 1 or owners.order_by("pk").first().user_id == target.pk:
            raise HTTPException(400, "Cannot remove original or sole owner")
    if level == PC.NONE:
        if previous == PC.NONE:
            raise HTTPException(400, "No explicit grant")
        model.objects.filter(**lookup).delete()
    elif previous != level:
        model.objects.update_or_create(
            **lookup, defaults={"grantor": user, "privilege": level}
        )


@router.put(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def grant(pk: str, body: Change, user=Depends(member)):
    """Set either user_id or group_id. Editors may grant up to edit. Groups cannot own."""
    change(pk, user, body.privilege, body.user_id, body.group_id, via_access=True)
    return {"success": "Resource access privileges added."}


@router.delete(ACCESS, status_code=202, response_model=Success, responses=ACL_ERRORS)
def revoke(
    pk: str,
    user_id: str | None = None,
    group_id: str | None = None,
    user=Depends(member),
):
    """Remove one explicit grant. Other grants and public reads remain effective."""
    change(pk, user, PC.NONE, user_id, group_id, via_access=True)
    return {"success": "Resource access privileges removed."}


@router.post(
    ROOT + "share/{privilege}/user/{user_id}/", status_code=204, responses=ACL_ERRORS
)
def share(
    pk: str,
    privilege: Literal["owner", "edit", "view", "none"],
    user_id: str,
    user=Depends(member),
):
    """Share by username, email or ID. Readers may grant view. Use none to revoke."""
    change(pk, user, PC.from_string(privilege), user_id=user_id)


@router.post(
    ROOT + "share/{privilege}/group/{group_id}/", status_code=204, responses=ACL_ERRORS
)
def share_group(
    pk: str,
    privilege: Literal["owner", "edit", "view", "none"],
    group_id: str,
    user=Depends(member),
):
    """Share by group name or ID. Members grant view or edit. Resource owners revoke."""
    change(pk, user, PC.from_string(privilege), group_id=group_id)


@router.get("/api/resources/{pk}/permission", response_model=EffectivePermission)
def permission(pk: str, user=Depends(current)):
    """Effective privilege for this request including public read access."""
    resource = lookup(pk)
    level = privilege(user, resource) if resource else PC.NONE
    return {"permission": ["", "owner", "edit", "view", "none"][level]}
