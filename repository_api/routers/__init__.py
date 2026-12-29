"""Public HTTP routes for the standalone repository."""

# Django must be configured before any router imports its ORM models.
from repository_api import db  # noqa: F401
