"""Pure converter using the 6016 schema adapter and sibling hsmodels virtualenv."""

import json
import re
import sys
from pathlib import Path

projects = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(projects / "hsmodels")]
from hs_core.hydroshare_schemaorg_adapter import (  # noqa: E402
    HydroshareMetadataAdapter,
)  # noqa: E402 - requires the isolated schema or helper path
from hsmodels.schemas.enums import RelationType  # noqa: E402 - requires the isolated schema or helper path


def convert(system, m, custom, status):
    def people(group):
        return [
            {k: v for k, v in p.items() if k in ("name", "organization")}
            for p in m.get(group, [])
            if p.get("name") or p.get("organization")
        ]

    src = dict(
        type=system["resource_type"],
        title=system["resource_title"],
        abstract=system.get("abstract") or "",
        creators=people("creators") or [{"name": a} for a in system["authors"]],
        contributors=people("contributors"),
        subjects=[v["value"] for v in m.get("subjects", [])],
        sharing_status=status,
        awards=[
            dict(
                funding_agency_name=a["agency_name"],
                title=a.get("award_title"),
                number=a.get("award_number"),
                funding_agency_url=a.get("agency_url") or None,
            )
            for a in m.get("funding_agencies", [])
        ],
    )
    rights = (m.get("rights") or "").strip()
    if rights:
        match = re.search(r"https?://[^\s]+$", rights)
        src["rights"] = (
            dict(statement=rights[: match.start()].strip() or rights, url=match[0])
            if match
            else dict(statement=rights)
        )
    for c in system.get("coverages") or m.get("coverages", []):
        if c["type"] in ("point", "box"):
            src["spatial_coverage"] = c["value"]
        if c["type"] == "period":
            src["period_coverage"] = c["value"]
    src["relations"] = []
    for r in m.get("relations", []):
        kind = RelationType.__members__.get(r["type"], r["type"])
        value = r["value"]
        if value.startswith(("https://", "http://")) and "," not in value:
            value = ", " + value
        src["relations"].append(dict(type=kind, value=value))
    d = HydroshareMetadataAdapter.to_catalog_record(src).model_dump(
        mode="json", by_alias=True, exclude_none=True, warnings=False
    )
    d["keywords"] = src["subjects"]
    d["additionalProperty"] = [
        {"@type": "PropertyValue", "name": k, "value": str(v)} for k, v in sorted(custom.items())
    ]
    return d


if __name__ == "__main__":
    print(json.dumps(convert(*json.load(sys.stdin)), allow_nan=False))
