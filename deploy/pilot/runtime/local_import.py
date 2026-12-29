"""Explicit Add to Pilot. Read an owned resource, commit a local snapshot, never submit upstream."""

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
from botocore.exceptions import ClientError
from fastapi import HTTPException
import beta_access
import beta_files
from schema import fields
from settings import META, safe_file

SCRATCH = Path("/scratch")
LIMIT = 10 * 1024 * 1024


def snapshot(request, rid):
    source = beta_access.preview(request, rid)
    if source.get("partial") or not source.get("name"):
        raise HTTPException(400)
    return {
        key: value
        for key, value in source.items()
        if key in fields and value not in (None, [])
    }


def import_existing(request, rid, pilot_s3):
    from uuid import uuid4

    temporary = []
    try:
        metadata = snapshot(request, rid)
        names = [name for name in beta_files.inventory(request, rid) if safe_file(name)]
        if len(names) > 2500 or len(set(names)) != len(names):
            raise HTTPException(413)
        inventory = []
        # Transfer a bounded batch for offline GDAL processing. The task broker
        # receives only a local key. No credentials or file bytes go into Redis.
        rasters = 0
        for name in names:
            item = {"name": name}
            inventory.append(item)
            if not name.lower().endswith((".tif", ".tiff")):
                continue
            item["pending"] = True
            if rasters >= 3 or request.state.beta[0].scope != "read write":
                continue
            rasters += 1
            data = beta_files.read(request, rid, "data/contents/" + name)
            if not 0 < len(data) <= LIMIT:
                continue
            path = SCRATCH / (rid + "-" + uuid4().hex)
            temporary.append(path)
            with path.open("xb") as handle:
                handle.write(data)
            item.update(
                scratch=path.name,
                sha256=hashlib.sha256(data).hexdigest(),
                size=len(data),
            )
        beta_access.check(request, rid)
        if not request.state.editable or metadata != snapshot(request, rid):
            raise HTTPException(409)
        body = json.dumps(
            {
                "source": "beta",
                "resource": rid,
                "metadata": metadata,
                "inventory": inventory,
                "importedAt": datetime.now(timezone.utc).isoformat(),
            },
            allow_nan=False,
        ).encode()
        if len(body) > 1048576:
            raise HTTPException(413)
        if request.state.beta[-1] <= time.time():
            raise HTTPException(401)
        pilot_s3.put_object(
            Bucket=META,
            Key=rid + "/.hsmetadata/import.json",
            IfNoneMatch="*",
            Body=body,
        )
        temporary.clear()  # owned by the worker after acceptance
        return {"processing": True}
    except HTTPException:
        raise
    except ClientError as exc:
        status = exc.response["ResponseMetadata"]["HTTPStatusCode"]
        raise HTTPException(status if status in (400, 403, 412, 413) else 503) from None
    except Exception:
        raise HTTPException(503, "Unable to verify source or pilot storage") from None
    finally:
        for path in temporary:
            path.unlink(missing_ok=True)
