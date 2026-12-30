"""Insert identities into the retained HydroShare tables. Never migrate existing rows."""

from django.db import connection
from .db import Resource, lookup
from hs_access_control.models import Page, ResourceAccess


def insert(model, values):
    # Names come only from fixed program constants. The bundled dump predates
    # cached_metadata and review_pending, and still has resource_federation_path.
    table = model._meta.db_table
    with connection.cursor() as cursor:
        columns = {
            f.name
            for f in connection.introspection.get_table_description(cursor, table)
        }
        fields = [k for k in values if k in columns]
        cursor.execute(
            f"INSERT INTO {table} ({','.join(fields)}) VALUES ({','.join(['%s'] * len(fields))})",
            [values[k] for k in fields],
        )


def allocate(short_id, user):
    page = Page.objects.create(title=short_id, slug=short_id)
    insert(
        Resource,
        dict(
            page_ptr_id=page.pk,
            short_id=short_id,
            creator_id=user.pk,
            user_id=user.pk,
            last_changed_by_id=user.pk,
            quota_holder_id=user.pk,
            doi="",
            content="",
            comments_count=0,
            rating_count=0,
            rating_sum=0,
            rating_average=0,
            resource_type="CompositeResource",
            extra_metadata="",
            extra_data="",
            download_count=0,
            view_count=0,
            resource_federation_path="",
            cached_metadata="{}",
            spam_allowlisted=False,
        ),
    )
    access = ResourceAccess(resource_id=page.pk)
    insert(
        ResourceAccess,
        dict(
            {
                f.column: getattr(access, f.attname)
                for f in ResourceAccess._meta.fields
                if not f.primary_key
            },
            review_pending=False,
        ),
    )
    resource = lookup(short_id)
    if not resource or resource.pk != page.pk:
        raise ValueError("Ambiguous resource identity")
    return resource
