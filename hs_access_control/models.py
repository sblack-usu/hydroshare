from django.contrib.auth.models import Group, User
from django.db import models


class BaseResource(models.Model):
    short_id = models.CharField(max_length=32, primary_key=True)
    published = models.BooleanField(default=False)
    doi = models.CharField(max_length=80, blank=True)


class PrivilegeCodes(object):
    """
    Privilege codes describe what capabilities a user has for a thing
    Privilege is a numeric code 1-4:

        * 1 or PrivilegeCodes.OWNER:
            the user owns the object.

        * 2 or PrivilegeCodes.CHANGE:
            the user can change the content of the object but not its state.

        * 3 or PrivilegeCodes.VIEW:
            the user can view but not change the object.

        * 4 or PrivilegeCodes.NONE:
            the user has no privilege over the object.
    """

    OWNER = 1
    CHANGE = 2
    VIEW = 3
    NONE = 4
    CHOICES = (
        (OWNER, "Owner"),
        (CHANGE, "Change"),
        (VIEW, "View"),
        # (NONE, 'None') : disallow "no privilege" lines
    )
    # Names of privileges for printing
    NAMES = ("Unspecified", "Owner", "Change", "View", "None")

    @classmethod
    def from_string(self, privilege):
        """Converts a string representation to a PrivilegeCode"""
        if privilege.lower() == "view":
            return PrivilegeCodes.VIEW
        if privilege.lower() == "edit":
            return PrivilegeCodes.CHANGE
        if privilege.lower() == "owner":
            return PrivilegeCodes.OWNER
        if privilege.lower() == "none":
            return PrivilegeCodes.NONE
        return None


class PrivilegeBase(models.Model):
    class Meta:
        abstract = True

    @classmethod
    def get_privilege(cls, **kwargs):
        try:
            return cls.objects.get(**kwargs).privilege
        except cls.DoesNotExist:
            return PrivilegeCodes.NONE


class UserResourcePrivilege(PrivilegeBase):
    """Privileges of a user over a resource

    This model encodes privileges of individual users, like an access
    control list; see GroupResourcePrivilege and UserGroupPrivilege
    for other kinds of privilege.
    """

    privilege = models.IntegerField(
        choices=PrivilegeCodes.CHOICES, editable=False, default=PrivilegeCodes.VIEW
    )
    start = models.DateTimeField(editable=False, auto_now=True)

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="u2urp",
        help_text="user to be granted privilege",
    )

    resource = models.ForeignKey(
        BaseResource,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="r2urp",
        help_text="resource to which privilege applies",
    )

    grantor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="x2urp",
        help_text="grantor of privilege",
    )

    class Meta:
        unique_together = ("user", "resource")


class GroupAccess(models.Model):
    group = models.OneToOneField(
        Group, on_delete=models.CASCADE, related_name="gaccess"
    )
    active = models.BooleanField(default=True)


class UserGroupPrivilege(PrivilegeBase):
    """Privileges of a user over a group

    Having any privilege over a group is synonymous with membership.

    There is a reasonable meaning to PrivilegeCodes.NONE, which is to be
    a group member without the ability to discover the identities of other
    group members.  However, this is currently disallowed. It is used in the
    provenance models to record removing a privilege.
    """

    privilege = models.IntegerField(
        choices=PrivilegeCodes.CHOICES, editable=False, default=PrivilegeCodes.VIEW
    )
    start = models.DateTimeField(editable=False, auto_now=True)

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="u2ugp",
        help_text="user to be granted privilege",
    )

    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="g2ugp",
        help_text="group to which privilege applies",
    )

    grantor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="x2ugp",
        help_text="grantor of privilege",
    )

    class Meta:
        unique_together = ("user", "group")


class GroupResourcePrivilege(PrivilegeBase):
    """
    Privileges of a group over a resource.

    The group privilege over a resource is never directly meaningful;
    it is resolved instead into user privilege for each member of
    the group, as listed in UserGroupPrivilege above.
    """

    privilege = models.IntegerField(
        choices=PrivilegeCodes.CHOICES, editable=False, default=PrivilegeCodes.VIEW
    )
    start = models.DateTimeField(editable=False, auto_now=True)

    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="g2grp",
        help_text="group to be granted privilege",
    )

    resource = models.ForeignKey(
        BaseResource,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="r2grp",
        help_text="resource to which privilege applies",
    )

    grantor = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=False,
        editable=False,
        related_name="x2grp",
        help_text="grantor of privilege",
    )

    class Meta:
        unique_together = ("group", "resource")
