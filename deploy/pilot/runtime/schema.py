"""Authored projection shared by the web form and the S3 middleware."""

import json
from pathlib import Path

schema = json.loads(Path("/schemas/resource_edit_schema.json").read_text())
fields = {k: v for k, v in schema["properties"].items() if not v.get("readOnly")}
schema.update(properties=fields, required=["name"], additionalProperties=False)
fields["name"].update(minLength=1, maxLength=300, pattern=r"\S")
fields["description"].update(maxLength=8000)
fields["keywords"].update(maxItems=50)
