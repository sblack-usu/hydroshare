"""Local adaptation of hs_access_control UserAccess group workflows at 4d2ac28c4."""

from typing import Literal
from django.contrib.auth.models import Group
from django.db import transaction, IntegrityError
from django.db.models import Q
from fastapi import Depends, HTTPException
from pydantic import BaseModel, Field, ConfigDict
from db import PC, User
from hs_access_control.models import (
    GroupAccess,
    GroupPolicy,
    GroupMembershipRequest as Pending,
    UserGroupPrivilege as Membership,
)

Role = Literal["Owner", "Manager", "Member"]
roles = {"Owner": PC.OWNER, "Manager": PC.CHANGE, "Member": PC.VIEW}
labels = {v: k for k, v in roles.items()}


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Settings(Form):
    description: str = Field(
        min_length=1, max_length=3000, examples=["Local watershed survey team"]
    )
    purpose: str = Field(default="", max_length=500)
    privacy: Literal["public", "discoverable", "private"] = "private"
    auto_approve: bool = False
    requires_explanation: bool = False
    shareable: bool = True


class Create(Settings):
    name: str = Field(
        min_length=1,
        max_length=150,
        pattern=r"^[^/]+$",
        examples=["Catchment observers"],
    )


class Summary(BaseModel):
    id: int
    name: str
    description: str
    purpose: str
    privacy: str
    role: Role | None
    invited: bool
    requested: bool


class Person(BaseModel):
    id: int
    name: str
    role: Role


class RequestInfo(BaseModel):
    id: int
    user: int
    name: str
    invitation: bool
    explanation: str


class Detail(Summary):
    members: list[Person] | None
    pending: list[RequestInfo]
    auto_approve: bool
    requires_explanation: bool
    shareable: bool


class Join(Form):
    invite: int | None = Field(
        None, gt=0, description="Owner only. Omit to request your own membership."
    )
    explanation: str = Field("", max_length=300)


class Decision(Form):
    accept: bool


class Change(Form):
    role: Role


def visible(user):
    return (
        Group.objects.filter(gaccess__active=True)
        .filter(
            Q(g2ugp__user=user)
            | Q(policy__discoverable=True)
            | Q(g2gmrequest__invitation_to=user, g2gmrequest__redeemed=False)
        )
        .distinct()
    )


def load(gid, user, write=False):
    if write:
        # Take the SQLite write lock before rechecking membership and sole ownership.
        GroupAccess.objects.filter(group_id=gid, active=True).update(active=True)
    g = visible(user).filter(pk=gid).first()
    if not g:
        raise HTTPException(404, "Group unavailable")
    return g


def policy(g):
    return getattr(g, "policy", None) or GroupPolicy(group=g)


def level(g, user):
    return Membership.get_privilege(group=g, user=user)


def require(condition):
    if not condition:
        raise HTTPException(403, "Not permitted for this group role")


def conflict(message):
    raise HTTPException(409, message)


def summary(g, user):
    p = policy(g)
    pending = g.g2gmrequest.filter(redeemed=False)
    return dict(
        id=g.id,
        name=g.name,
        description=p.description,
        purpose=p.purpose,
        privacy="public"
        if p.public
        else "discoverable"
        if p.discoverable
        else "private",
        role=labels.get(level(g, user)),
        invited=pending.filter(invitation_to=user).exists(),
        requested=pending.filter(request_from=user, invitation_to=None).exists(),
    )


def detail(g, user):
    info = summary(g, user)
    p = policy(g)
    members = None
    if p.public or info["role"]:
        members = [
            dict(id=m.user_id, name=m.user.username, role=labels[m.privilege])
            for m in g.g2ugp.filter(user__is_active=True)
            .select_related("user")
            .order_by("privilege", "user_id")
        ]
    pending = g.g2gmrequest.filter(redeemed=False)
    if info["role"] != "Owner":
        pending = pending.filter(
            Q(invitation_to=user) | Q(request_from=user, invitation_to=None)
        )
    requests = []
    for r in pending:
        target = r.invitation_to or r.request_from
        requests.append(
            dict(
                id=r.pk,
                user=target.pk,
                name=target.username,
                invitation=bool(r.invitation_to_id),
                explanation=r.explanation or "",
            )
        )
    return dict(
        **info,
        members=members,
        pending=requests,
        auto_approve=p.auto_approve,
        requires_explanation=p.requires_explanation,
        shareable=p.shareable,
    )


def settings(g, body):
    GroupPolicy.objects.update_or_create(
        group=g,
        defaults={
            "description": body.description,
            "purpose": body.purpose,
            "public": body.privacy == "public",
            "discoverable": body.privacy != "private",
            "auto_approve": body.auto_approve and body.privacy != "private",
            "requires_explanation": body.requires_explanation,
            "shareable": body.shareable,
        },
    )
    if body.privacy == "private":
        g.g2gmrequest.filter(invitation_to=None, redeemed=False).update(redeemed=True)


def grant(g, user, actor, role=PC.VIEW):
    Membership.objects.update_or_create(
        group=g, user=user, defaults=dict(grantor=actor, privilege=role)
    )


def routes(app, member):
    root = "/api/groups"
    path = root + "/{gid}"
    requests = path + "/requests"
    members = path + "/members/{uid}"

    @app.get(root, response_model=list[Summary])
    def find_groups(user=Depends(member)):
        """Return group descriptions and the caller's membership, request and invitation status."""
        return [summary(g, user) for g in visible(user).order_by("name")]

    @app.post(root, response_model=Detail)
    @transaction.atomic
    def create_group(body: Create, user=Depends(member)):
        """Create a group with the caller as first owner. Private groups require invitations."""
        if (
            body.name.isdecimal()
            or Group.objects.filter(name__iexact=body.name).exists()
        ):
            conflict("Choose another group name")
        try:
            g = Group.objects.create(name=body.name)
        except IntegrityError:
            conflict("Choose another group name")
        GroupAccess.objects.create(group=g)
        grant(g, user, user, PC.OWNER)
        settings(g, body)
        return detail(g, user)

    @app.get(path, response_model=Detail)
    def show_group(gid: int, user=Depends(member)):
        """Only members see nonpublic rosters. Only owners see all pending requests."""
        return detail(load(gid, user), user)

    @app.put(path, response_model=Detail)
    @transaction.atomic
    def configure_group(gid: int, body: Settings, user=Depends(member)):
        """Replace group settings. Making a group private closes pending applications and disables automatic joins."""
        g = load(gid, user, True)
        require(level(g, user) == PC.OWNER)
        settings(g, body)
        return detail(Group.objects.get(pk=gid), user)

    @app.post(requests, response_model=Detail)
    @transaction.atomic
    def join_group(gid: int, body: Join, user=Depends(member)):
        """Use {} for self-service membership. Owners may invite one active local user by ID. No emails."""
        g = load(gid, user, True)
        p = policy(g)
        target = user
        if body.invite:
            require(level(g, user) == PC.OWNER)
            target = (
                User.objects.filter(pk=body.invite, is_active=True)
                .exclude(username="visitor")
                .first()
            )
            if not target:
                raise HTTPException(404, "Unknown user")
        else:
            require(p.discoverable)
            if p.requires_explanation and not body.explanation:
                raise HTTPException(422, "Explain why you want to join")
        if (
            level(g, target) != PC.NONE
            or g.g2gmrequest.filter(redeemed=False)
            .filter(
                Q(invitation_to=target) | Q(request_from=target, invitation_to=None)
            )
            .exists()
        ):
            conflict("Membership or request already exists")
        if not body.invite and p.auto_approve:
            owner = (
                g.g2ugp.filter(privilege=PC.OWNER, user__is_active=True)
                .order_by("start")
                .first()
            )
            if not owner:
                conflict("No active owner")
            grant(g, user, owner.user)
        else:
            Pending.objects.create(
                group_to_join=g,
                request_from=user,
                invitation_to=target if body.invite else None,
                explanation=body.explanation,
            )
        return detail(g, user)

    @app.post(requests + "/{request_id}", status_code=204)
    @transaction.atomic
    def decide_group(gid: int, request_id: int, body: Decision, user=Depends(member)):
        """Accept or decline a request or invitation. Send accept=false to withdraw your own pending request."""
        g = load(gid, user, True)
        r = g.g2gmrequest.filter(pk=request_id, redeemed=False).first()
        if not r:
            raise HTTPException(404, "Pending request unavailable")
        owner = level(g, user) == PC.OWNER
        if r.invitation_to_id:
            require(r.invitation_to_id == user.pk or (owner and not body.accept))
            actor = r.request_from
            target = r.invitation_to
        else:
            require(owner or (user == r.request_from and not body.accept))
            actor = user
            target = r.request_from
        if body.accept:
            require(
                target.is_active and actor.is_active and level(g, actor) == PC.OWNER
            )
            if level(g, target) != PC.NONE:
                conflict("Already a member")
            grant(g, target, actor)
        r.redeemed = True
        r.save()

    def change(gid, uid, user, new):
        g = load(gid, user, True)
        actor = level(g, user)
        row = g.g2ugp.filter(user_id=uid).first()
        require(
            actor == PC.OWNER
            or user.pk == uid
            or (actor == PC.CHANGE and new == PC.CHANGE and policy(g).shareable)
        )
        if not row:
            raise HTTPException(404, "Membership unavailable")
        old = row.privilege
        if actor != PC.OWNER and new != PC.NONE:
            require(
                policy(g).shareable and actor <= new and (uid == user.pk or old > new)
            )
        if old == PC.OWNER and new != PC.OWNER:
            if (
                not g.g2ugp.filter(privilege=PC.OWNER, user__is_active=True)
                .exclude(user_id=uid)
                .exists()
            ):
                conflict("Keep at least one active owner")
            g.g2gmrequest.filter(
                request_from_id=uid, invitation_to__isnull=False
            ).update(redeemed=True)
        if new == PC.NONE:
            row.delete()
        else:
            grant(g, row.user, user, new)

    @app.put(members, status_code=204)
    @transaction.atomic
    def group_role(gid: int, uid: int, body: Change, user=Depends(member)):
        """Modify an existing role. The last active owner cannot leave or be demoted."""
        change(gid, uid, user, roles[body.role])

    @app.delete(members, status_code=204)
    @transaction.atomic
    def leave_group(gid: int, uid: int, user=Depends(member)):
        """Leave or remove a member. Group-derived resource privileges are recomputed on the next request."""
        change(gid, uid, user, PC.NONE)
