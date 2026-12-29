from typing import Literal

"""Atlas-backed endpoints for the HydroShare Discover SPA."""

import re
from django.db.models import Q
from fastapi import Depends, HTTPException, Request, Query
from fastapi.responses import FileResponse
from db import Resource
from settings import ENABLED

BASE = "/api/discover/"
FIELDS = {
    "keyword": "keywords",
    "creatorName": "people",
    "fundingFunderName": "funders",
    "fundingGrantName": "funding.name",
    "associatedMediaName": "files",
}
SORT = {
    "name": "name",
    "creatorName": "firstAuthor",
    "dateCreated": "dateCreated",
    "datePublished": "datePublished",
    "lastModified": "dateModified",
    "relevance": "rank",
}
HINTS = {
    "subject": "keywords",
    "creator": "people",
    "funder": "funders",
    "term": "name",
}


def visible(user):
    qs = Resource.objects.all()
    if not user.is_superuser:
        qs = qs.filter(
            Q(published=True)
            | Q(r2urp__user=user)
            | Q(r2grp__group__gaccess__active=True, r2grp__group__g2ugp__user=user)
        )
    return list(qs.values_list("pk", flat=True).distinct())


def projection(row):
    url = "/resource-v2/" + row["_id"]
    if not row.get("spatialCoverage") and "GeoTIFF" in ENABLED:
        for part in row.get("hasPart", []):
            extent = part.get("subjectOf", {}).get("spatialCoverage", {})
            if extent.get("srs", {}).get("code") == "EPSG:4326" and extent.get(
                "geo", {}
            ).get("box"):
                south, west, north, east = extent["geo"]["box"].split()
                row["spatialCoverage"] = {
                    "geo": {
                        "@type": "GeoShape",
                        "box": " ".join([north, east, south, west]),
                    }
                }
                break
    return {
        **row,
        "identifier": [url],
        "url": url,
        "additionalType": "CompositeResource",
        "creativeWorkStatus": {"name": row["creativeWorkStatus"]},
        "creator": row.get("creator", []),
        "contributor": row.get("contributor", []),
        "keywords": row.get("keywords", []),
    }


def routes(app, catalog, current):
    @app.get("/resource-v2/{rid}", include_in_schema=False)
    def landing(rid: str):
        return FileResponse("/vue/index.html")

    @app.get(BASE + "{operation}")
    def search(
        operation: Literal["search", "facets", "typeahead"],
        request: Request,
        user=Depends(current),
        term: str = Query("", max_length=256),
        pageSize: int = Query(20, ge=1, le=100),
        pageNumber: int = Query(1, ge=1),
        paginationToken: str = "",
        field: str = "term",
        sortBy: str = "relevance",
        order: str = "desc",
    ):
        """Search current grants, aggregate matching facets or request typeahead suggestions.

        Filter by keyword, creatorName, fundingFunderName, fundingGrantName, associatedMediaName,
        creativeWorkStatus or contentType. Year pairs use Start/End on dateCreated, published,
        dateModified and dataCoverage. Repeated type/status parameters are alternatives.
        """
        q = request.query_params
        scope = {"_id": {"$in": visible(user)}}
        pipeline = []
        hints = operation.startswith("typeahead")
        if term.strip() and not hints:
            pipeline = [
                {
                    "$search": {
                        "index": "fuzzy_search",
                        "text": {
                            "query": term,
                            "path": [
                                "name",
                                "description",
                                "keywords",
                                "people",
                                "funders",
                                "files",
                                "content_types",
                            ],
                        },
                    }
                },
                {"$set": {"rank": {"$meta": "searchScore"}}},
            ]
        for param, key in FIELDS.items():
            if q.get(param):
                scope[key] = {"$regex": re.escape(q[param][:256]), "$options": "i"}
        for param, key in (
            ("creativeWorkStatus", "creativeWorkStatus"),
            ("contentType", "content_types"),
        ):
            values = q.getlist(param)
            if values:
                if param == "contentType" and not set(values) <= ENABLED.keys():
                    raise HTTPException(400, "Disabled type")
                scope[key] = {"$in": values}
        for param, key in (
            ("dateCreated", "dateCreated"),
            ("published", "datePublished"),
            ("dateModified", "dateModified"),
            ("dataCoverage", "temporalCoverage"),
        ):
            for suffix, op in (("Start", "$gte"), ("End", "$lte")):
                year = q.get(param + suffix)
                if not year:
                    continue
                if not re.fullmatch("[0-9]{4}", year):
                    raise HTTPException(400, "Invalid year")
                path = key
                if param == "dataCoverage":
                    path += ".startDate" if suffix == "Start" else ".endDate"
                scope.setdefault(path, {})[op] = year + ("~" if suffix == "End" else "")
        pipeline.append({"$match": scope})

        def run(extra):
            return list(catalog.aggregate(pipeline + extra, maxTimeMS=8000))

        if hints:
            path = HINTS.get(field, "name")
            rows = run(
                [
                    {"$unwind": "$" + path},
                    {"$match": {path: {"$regex": re.escape(term), "$options": "i"}}},
                    {"$sortByCount": "$" + path},
                    {"$limit": 10},
                ]
            )
            return [
                {"highlights": [{"texts": [{"type": "hit", "value": r["_id"]}]}]}
                for r in rows
            ]
        if operation == "facets":
            facets = run(
                [
                    {
                        "$facet": {
                            k: [
                                {"$unwind": "$" + k},
                                {"$sortByCount": "$" + k},
                                {"$limit": 50},
                            ]
                            for k in (
                                "creativeWorkStatus",
                                "content_types",
                                "keywords",
                                "people",
                                "funders",
                            )
                        }
                        | {"total": [{"$count": "count"}]}
                    }
                ]
            )[0]
            return facets
        offset = (
            int(paginationToken)
            if paginationToken.isdecimal()
            else (pageNumber - 1) * pageSize
        )
        rows = run(
            [
                {
                    "$sort": {
                        SORT.get(sortBy, "rank"): 1 if order == "asc" else -1,
                        "_id": 1,
                    }
                },
                {"$skip": offset},
                {"$limit": pageSize},
            ]
        )
        return [
            {
                "_id": r["_id"],
                "document": [projection(r)],
                "paginationToken": str(i),
                "highlights": [],
            }
            for i, r in enumerate(rows, offset + 1)
        ]
