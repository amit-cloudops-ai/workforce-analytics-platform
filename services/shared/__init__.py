"""Shared helpers for every API Lambda: auth, responses, errors, CORS (WFA-019).

Lambda packaging copies this folder next to ``handler.py`` as ``shared/``; tests import it as
``services.shared``. Keep every import inside this package relative so both layouts work, and use
only the standard library so the Lambda zips stay dependency-free.
"""

from .auth import ALLOWED_GROUPS, parse_groups, require_group
from .responses import ALLOWED_ORIGIN_ENV, dumps, error, ok

__all__ = ["ALLOWED_GROUPS", "ALLOWED_ORIGIN_ENV", "dumps", "error", "ok", "parse_groups", "require_group"]
