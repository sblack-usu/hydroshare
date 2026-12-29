"""Documentation for the standalone API, including streamed responses and Atlas result shapes."""

import json

from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel, TypeAdapter

from repository_api.models.responses import (
    SummaryDataset,
    InventoryGraph,
    Export,
    FileTrace,
    FileFacts,
    CanonicalDataset,
    Configuration,
    Created,
    Facets,
    GenerationManifest,
    Hint,
    Hit,
    LocalSession,
    MyResources,
    Problem,
    Publication,
    ScopedKey,
    Targets,
)
from repository_api.settings import schema as resource_schema

IDENTITY = "Identity & configuration"
RESOURCE = "Resources"
META = "Metadata"
FILES = "Files & S3 access"
ACL = "Sharing & access control"
FIND = "Discover"
PUB = "Publication"
READ = "Published records allow anonymous reads. Private records require a direct or active group grant."
EDIT = "Requires an owner or editor on an unpublished resource. Publication or a pending deposit locks writes."
MEMBER = "Requires a signed-in local user."
OWNER = "Only an owner can publish. Mock by default. Optional DataCite test sandbox only, never production."
READER = (
    "Requires a signed-in reader. Owners may manage other grants. Non-owners may extend "
    "access only up to their own level on private records."
)
GROUPS = "Groups & membership"
OPS = {
    "summary": (
        META,
        "Read compact dataset metadata",
        READ + " No inline files. Follow subjectOf MediaObjects for this generation.",
        [403, 404, 409],
    ),
    "directory": (
        FILES,
        "List a live directory",
        READ + " Follow cursor for subsequent pages.",
        [400, 403, 404],
    ),
    "file_record": (
        META,
        "Read a snapshot file",
        READ + " Use the exact relative path. Older revisions require edit rights.",
        [403, 404, 409],
    ),
    "inventory": (
        META,
        "Read a linked JSON-LD manifest or full export",
        READ
        + " Resolve subjectOf links explicitly. Older snapshots require edit rights.",
        [403, 404, 409],
    ),
    "find_groups": (
        GROUPS,
        "Find groups and invitations",
        MEMBER + " Hidden groups require membership or invitation.",
        [],
    ),
    "create_group": (
        GROUPS,
        "Create a local group",
        MEMBER + " Names must be unique and cannot be numeric.",
        [409],
    ),
    "show_group": (
        GROUPS,
        "View group details",
        MEMBER + " Public rosters are visible to local users.",
        [404],
    ),
    "configure_group": (
        GROUPS,
        "Edit group privacy and enrollment",
        "Owner only. Resource grants are independent.",
        [404],
    ),
    "join_group": (
        GROUPS,
        "Request membership or invite someone",
        MEMBER
        + " Open enrollment grants Member immediately. Invitations require an owner.",
        [404, 409],
    ),
    "decide_group": (
        GROUPS,
        "Resolve a pending membership",
        "Owners decide applications. Only invitees can accept invitations. Owners can cancel invitations.",
        [404, 409],
    ),
    "group_role": (
        GROUPS,
        "Change membership role",
        "Owners control roles. Managers may promote Members to Manager or step down if sharing is enabled.",
        [404, 409],
    ),
    "leave_group": (
        GROUPS,
        "Leave a group or remove a member",
        "Owners can remove others. Any member can leave except the sole owner.",
        [404, 409],
    ),
    "config": (
        IDENTITY,
        "Read enabled types and form schemas",
        "Public. Generic has file facts only. Scientific adds the GeoTIFF form and extraction.",
        [],
    ),
    "session": (
        IDENTITY,
        "Check identity or request sign-in",
        "Public by default. Use require=true for an HTTP Basic challenge on this origin.",
        [401],
    ),
    "create": (
        RESOURCE,
        "Create a private resource",
        MEMBER + " The caller becomes the original owner.",
        [401, 403, 413],
    ),
    "workspace": (
        RESOURCE,
        "List my resources and collaborations",
        MEMBER + " Fetch display metadata separately using each returned resource ID.",
        [401],
    ),
    "canonical": (
        META,
        "Read canonical dataset JSON-LD",
        READ
        + " The projection can lag accepted edits. Find effective GeoTIFF metadata by relative name "
        'with `dataset.hasPart.find(part => part.name === "logan1.tif")?.subjectOf`.',
        [403, 404],
    ),
    "authored": (
        META,
        "Read authored resource fields",
        READ + " Retain the quoted ETag for replacement.",
        [403, 404],
    ),
    "edit": (
        META,
        "Replace authored resource fields",
        EDIT
        + " Obtain If-Match from the authored document, not the canonical projection.",
        [401, 403, 412, 413],
    ),
    "read_edits": (
        META,
        "Read authored GeoTIFF overrides",
        "Scientific only. Requires current editor or owner rights.",
        [403, 404, 409],
    ),
    "write_edits": (
        META,
        "Set or reset GeoTIFF overrides",
        EDIT
        + " Scientific only. An empty object resets all overrides. Use clear for optional inherited values.",
        [403, 404, 409, 412, 413, 428],
    ),
    "manifest": (
        META,
        "Inspect protected generation provenance",
        (
            "Only current editors and owners. Contains retained inputs, superseded values and "
            "merge activity. Never distribute as public metadata."
        ),
        [403, 404],
    ),
    "scoped_credentials": (
        FILES,
        "Issue temporary scoped S3 credentials",
        MEMBER
        + " A reader can request a key. Use path-style SigV4, us-east-1. Never log or share the returned secret.",
        [401, 403],
    ),
    "upload": (
        FILES,
        "Upload a new file",
        EDIT
        + " Supply 1 byte to 10 MiB. The wrapper applies If-None-Match * to prevent replacement.",
        [400, 401, 403, 412, 413],
    ),
    "download": (
        FILES,
        "Download file bytes",
        READ + " Retain the returned ETag before copying, moving or deleting.",
        [400, 403, 404],
    ),
    "transfer": (
        FILES,
        "Copy, move or rename a file",
        EDIT
        + " A trusted move copies matching authored metadata and preserves independent destination edits.",
        [400, 401, 403, 404, 409, 412],
    ),
    "remove_file": (
        FILES,
        "Remove a file by revision",
        EDIT + " This removes bytes. It cannot be undone through this API.",
        [400, 401, 403, 404, 412],
    ),
    "access": (
        ACL,
        "List explicit resource grants",
        MEMBER
        + " Requires resource access. Omit include_targets for a compact response.",
        [401, 403],
    ),
    "grant": (
        ACL,
        "Set an explicit user or group grant",
        (
            "Requires an editor or owner. Only owners may remove others’ grants or promote another"
            " owner. Original and sole owners are protected."
        ),
        [400, 401, 403, 404],
    ),
    "revoke": (
        ACL,
        "Revoke an explicit grant",
        "Requires an editor or owner. Only owners may revoke others. Specify exactly one target.",
        [400, 401, 403, 404],
    ),
    "share": (
        ACL,
        "Share with a user by name or ID",
        READER + " Group access remains independent.",
        [400, 401, 403, 404],
    ),
    "share_group": (
        ACL,
        "Share with an active group",
        READER + " Group ownership is forbidden.",
        [400, 401, 403, 404],
    ),
    "permission": (
        ACL,
        "Resolve my effective resource role",
        "Public. Unknown or inaccessible IDs return none. Pending publication may still prevent writes.",
        [],
    ),
    "search": (
        FIND,
        "Search, count facets or suggest terms",
        READ
        + (
            " Live access is applied before counts and paging. Atlas text updates asynchronously. "
            "GeoTIFF is available in scientific only."
        ),
        [400],
    ),
    "publish": (
        PUB,
        "Publish and register a test identifier",
        OWNER
        + (
            " Wait for resource and file edits to merge. Publication makes content public and "
            "freezes edits. Reconcile ambiguous deposits before retrying."
        ),
        [401, 403, 409, 422, 502],
    ),
}
PARAMS = {
    "recursive": "List descendant files instead of one directory level.",
    "kind": "files, types or export.",
    "identity": "Optional expected file incarnation.",
    "cursor": "Continuation token from the last live directory page.",
    "limit": "Rows per page, up to 250.",
    "folder": "Relative folder path without a trailing slash.",
    "x-file-identity": "Selected hasPart item's hs:fileIdentity or legacy for a pre-upgrade file. Mismatch gives 409.",
    "gid": "Local group ID from Find groups.",
    "uid": "Existing group member's numeric user ID.",
    "request_id": "Pending request or invitation ID from the group detail.",
    "pk": "Local 32-character hexadecimal resource ID returned by creation.",
    "generation": "Generation ID from hs:generation in the canonical JSON-LD.",
    "require": "Challenge anonymous clients for local credentials.",
    "name": (
        "Relative path, for example surveys/elevation.tif. Separate folders with / and URL-"
        "encode each segment. No empty, hidden or parent segments."
    ),
    "if-match": "Quoted ETag of the source document or file. On a 412, fetch it again and reconcile before retrying.",
    "if-none-match": "Send * only when creating a file override for the first time.",
    "include_targets": "Include eligible local subjects and original-owner protection for the sharing dialog.",
    "privilege": "owner, edit, view or none to revoke. Groups cannot own.",
    "user_id": "Local account ID, username or unique email.",
    "group_id": "Active local group name or numeric ID.",
    "operation": "search returns paged rows, facets returns counts, typeahead returns matching suggestions.",
    "term": "Atlas text query or typeahead prefix. Leave empty to browse.",
    "pageSize": "Maximum number of results in this response.",
    "pageNumber": "One-based page number when not using a continuation token.",
    "paginationToken": "Use the last returned row token to resume a search.",
    "field": "Typeahead source. Choose term, subject, creator or funder.",
    "sortBy": "relevance, name, creatorName, dateCreated, datePublished or lastModified.",
    "order": "Sort direction, asc or desc.",
}
ERRORS = {
    400: "Invalid path, filter or grant.",
    401: "Sign in with an active local account.",
    403: "Insufficient current rights or locked content.",
    404: "Missing object, pending extraction, unknown target or disabled profile.",
    409: "A concurrent change or pending deposit requires reconciliation.",
    412: "Stale ETag or existing destination. Refresh before retrying.",
    413: "Content exceeds the accepted size.",
    422: "Invalid parameters, document or publication settings.",
    428: "Supply exactly one conditional header.",
    502: "Unconfirmed sandbox response. Reconcile the deposit before retrying.",
}

RESULTS = {
    "session": LocalSession,
    "config": Configuration,
    "create": Created,
    "publish": Publication,
    "scoped_credentials": ScopedKey,
    "workspace": MyResources,
    "canonical": CanonicalDataset,
    "manifest": GenerationManifest | FileTrace,
    "inventory": InventoryGraph | Export,
    "summary": SummaryDataset,
    "file_record": FileFacts,
    "search": list[Hit] | Facets | list[Hint],
}
EXAMPLES = {
    "create_group": {
        "name": "River observers",
        "privacy": "discoverable",
        "description": "Survey team",
    },
    "configure_group": {
        "description": "Survey team",
        "privacy": "public",
        "auto_approve": True,
    },
    "join_group": {"explanation": "I survey this watershed."},
    "decide_group": {"accept": True},
    "group_role": {"role": "Manager"},
    "create": {"name": "Elevation survey"},
    "edit": {"name": "Elevation survey", "keywords": ["terrain"]},
    "write_edits": {"bandName": "Snow depth", "unit": "cm"},
    "grant": {"user_id": "bob", "privilege": 3},
    "transfer": {"action": "copy", "destination": "archive/elevation.tif"},
}


def install(app):
    @app.get("/docs", include_in_schema=False)
    def docs():
        return get_swagger_ui_html(
            openapi_url="/openapi.json",
            title="HydroShare API",
            swagger_js_url="/swagger-ui-bundle.js",
            swagger_css_url="/swagger-ui.css",
            swagger_favicon_url="/favicon.ico",
            swagger_ui_parameters={
                "defaultModelsExpandDepth": -1,
                "validatorUrl": None,
            },
        )


def enrich(spec):
    spec["info"]["description"] = (
        "Local standalone repository. Use HTTP Basic over loopback. Metadata and files go "
        "through the signed S3 proxy. A 202 acknowledges acceptance, not completed indexing. "
        "Only mock or test DOI registration is supported."
    )
    spec["tags"] = [
        {"name": n} for n in (IDENTITY, RESOURCE, META, FILES, ACL, GROUPS, FIND, PUB)
    ]
    components = spec["components"]["schemas"]

    def schema(model):
        obj = TypeAdapter(model).json_schema(
            ref_template="#/components/schemas/{model}"
        )
        components.update(obj.pop("$defs", {}))
        if isinstance(model, type) and issubclass(model, BaseModel):
            components[model.__name__] = obj
            return {"$ref": "#/components/schemas/" + model.__name__}
        return obj

    problem = schema(Problem)
    components["ACL"]["properties"]["targets"] = {
        "anyOf": [schema(Targets), {"type": "null"}]
    }
    for path, methods in spec["paths"].items():
        for verb, op in methods.items():
            name = op["operationId"].split("_api_")[0]
            tag, title, rule, errors = OPS[name]
            op["tags"] = [tag]
            op["summary"] = title
            op["description"] = rule + "\n\n" + op.get("description", "")
            if tag in (META, FILES):
                op["description"] += (
                    "\n\nThe wrapper resolves object keys. The signed S3 proxy checks current grants."
                )
            if name in (
                "session",
                "canonical",
                "summary",
                "inventory",
                "file_record",
                "directory",
                "authored",
                "permission",
                "download",
                "search",
            ):
                op.setdefault("security", []).append({})
            for param in op.get("parameters", []):
                param["description"] = PARAMS[
                    param["name"] if param["name"] in PARAMS else param["name"].lower()
                ]
            if name == "search":
                for key in [
                    "keyword",
                    "creatorName",
                    "fundingFunderName",
                    "fundingGrantName",
                    "associatedMediaName",
                    "creativeWorkStatus",
                    "contentType",
                ] + [
                    k + s
                    for k in (
                        "dateCreated",
                        "published",
                        "dateModified",
                        "dataCoverage",
                    )
                    for s in ("Start", "End")
                ]:
                    many = key in ("contentType", "creativeWorkStatus")
                    year = key.endswith(("Start", "End"))
                    op["parameters"].append(
                        {
                            "name": key,
                            "in": "query",
                            "required": False,
                            "description": "Inclusive four-digit year."
                            if year
                            else "Repeat for alternatives."
                            if many
                            else "Case-insensitive substring match.",
                            "schema": {"type": "array", "items": {"type": "string"}}
                            if many
                            else {
                                "type": "string",
                                **({"pattern": "^[0-9]{4}$"} if year else {}),
                            },
                        }
                    )
            if name in EXAMPLES:
                op["requestBody"]["content"]["application/json"]["example"] = EXAMPLES[
                    name
                ]
            responses = op["responses"]
            success = next(
                responses[k] for k in ("200", "202", "204") if k in responses
            )
            if name in RESULTS:
                mime = (
                    "application/ld+json"
                    if name in ("canonical", "summary", "inventory")
                    else "application/json"
                )
                success["content"] = {mime: {"schema": schema(RESULTS[name])}}
            if name == "download":
                success["content"] = {
                    "application/octet-stream": {
                        "schema": {"type": "string", "format": "binary"}
                    }
                }
            if name in ("upload", "download"):
                success["headers"] = {
                    "ETag": {
                        "description": "Quoted source revision.",
                        "schema": {"type": "string"},
                    }
                }
            if name in ("upload", "edit", "write_edits", "remove_file"):
                success.pop("content", None)
            if "202" in responses:
                success["description"] = (
                    "Grant applied immediately."
                    if tag == ACL
                    else "Accepted. Re-read the canonical record after asynchronous processing."
                )
            for code in set(
                errors
                + ([401] if name != "config" else [])
                + ([403] if verb != "get" else [])
                + ([422] if "422" in responses else [])
            ):
                responses[str(code)] = {
                    "description": ERRORS[code],
                    "content": {"application/json": {"schema": problem}},
                }


def contract(app):
    if app.openapi_schema:
        return app.openapi_schema
    spec = get_openapi(title=app.title, version=app.version, routes=app.routes)
    edit = json.loads(
        json.dumps(resource_schema).replace("#/definitions/", "#/components/schemas/")
    )
    components = spec["components"]["schemas"]
    # Preserve the two original component IDs used by generated clients.
    # FastAPI qualifies duplicate Change names with the Python module path.
    for module, previous in (("access", "web"), ("groups", "groups")):
        new_id = f"repository_api__models__{module}__Change"
        public_id = previous + "__Change"
        components[public_id] = components.pop(new_id)
        for methods in spec["paths"].values():
            for operation in methods.values():
                content = operation.get("requestBody", {}).get("content", {})
                body = content.get("application/json", {}).get("schema", {})
                if body.get("$ref") == "#/components/schemas/" + new_id:
                    body["$ref"] = "#/components/schemas/" + public_id
    components.update(edit.pop("definitions"))
    components["AuthoredMetadata"] = edit
    content = {
        "application/json": {
            "schema": {"$ref": "#/components/schemas/AuthoredMetadata"}
        }
    }
    path = spec["paths"]["/api/resources/{pk}/authored"]
    path["get"]["responses"]["200"]["content"] = content
    for op in [path["put"], spec["paths"]["/api/resources"]["post"]]:
        op["requestBody"]["content"] = content
    enrich(spec)
    app.openapi_schema = spec
    return spec
