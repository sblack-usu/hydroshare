from django.contrib.auth.models import User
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
