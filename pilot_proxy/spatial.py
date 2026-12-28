"""Complete JSON-LD defaults omitted by JSON Forms, without changing authored bytes."""


def normalize(doc):
    if "spatialCoverage" not in doc:
        return doc
    place = doc["spatialCoverage"]
    if not isinstance(place, dict) or set(place) - {"@type", "name", "geo", "additionalProperty", "srs"}:
        raise ValueError
    place = {"@type": "Place", **place}
    if place["@type"] != "Place":
        raise ValueError
    if "geo" in place:
        geo = place["geo"]
        if not isinstance(geo, dict):
            raise ValueError
        if "box" in geo:
            if (
                geo.get("validate_bbox", True) is not True
                or set(geo) - {"@type", "box", "validate_bbox"}
                or not isinstance(geo["box"], str)
            ):
                raise ValueError
            n, e, s, w = map(float, geo["box"].split())
            if not (-90 <= s < n <= 90 and -180 <= w < e <= 180):
                raise ValueError
            kind = "GeoShape"
            geo = {**geo, "box": " ".join(geo["box"].split())}
        else:
            if set(geo) - {"@type"} != {"latitude", "longitude"}:
                raise ValueError
            for key, limit in (("latitude", 90), ("longitude", 180)):
                v = geo[key]
                if type(v) not in (float, int) or not -limit <= v <= limit:
                    raise ValueError
            kind = "GeoCoordinates"
        if geo.get("@type", kind) != kind:
            raise ValueError
        place["geo"] = {"@type": kind, **geo}
    elif not isinstance(place.get("name"), str) or not place["name"].strip():
        raise ValueError
    return {**doc, "spatialCoverage": place}


def merge_files(base, facts):
    """One unambiguous extracted extent can supply a missing resource geometry."""
    doc = {**base, "hasPart": facts}
    place = dict(doc.get("spatialCoverage") or {})
    if "geo" not in place:
        extents = []
        for part in facts:
            value = part.get("spatialCoverage")
            if isinstance(value, list) and len(value) == 4:
                w, s, e, n = value
                value = {"geo": {"box": f"{n} {e} {s} {w}"}}
            if isinstance(value, dict) and value.get("geo"):
                extents.append(normalize({"spatialCoverage": value})["spatialCoverage"])
        if len(extents) == 1:
            doc["spatialCoverage"] = {**extents[0], **place}
    return doc
