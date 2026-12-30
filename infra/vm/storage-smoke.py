"""Provider contract check using synthetic identifiers and ordinary local ADC."""

import os
import uuid

from google.cloud import storage
from google.api_core.exceptions import PreconditionFailed

assert not os.getenv("STORAGE_EMULATOR_HOST")
client = storage.Client(project="cuahsi-workflows")
for suffix in ("data", "metadata", "pending"):
    bucket = client.get_bucket("cuahsi-workflows-hs-check-scientific-" + suffix)
    assert bucket.location == "US-CENTRAL1"
    assert bucket.iam_configuration.public_access_prevention == "enforced"
    assert bucket.iam_configuration.uniform_bucket_level_access_enabled
    assert bucket.versioning_enabled == (suffix != "pending")
    key = "synthetic-check/" + uuid.uuid4().hex
    b = bucket.blob(key)
    body = b"HydroShare disposable check\n"
    b.upload_from_string(body, if_generation_match=0)
    version = b.generation
    assert b.download_as_bytes(if_generation_match=version) == body
    try:
        bucket.blob(key).upload_from_string(b"duplicate", if_generation_match=0)
    except PreconditionFailed:
        pass
    else:
        raise AssertionError("GCS accepted duplicate")
    b.delete(if_generation_match=version)
    print(
        "PASS",
        suffix,
        "regional IAM settings, generation, bytes, conditional conflict and cleanup",
    )
