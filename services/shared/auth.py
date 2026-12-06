"""Cognito group authorisation for API Gateway HTTP API (payload v2.0) JWT authorizer events (WFA-019)."""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from .responses import error

LOGGER = logging.getLogger(__name__)

ALLOWED_GROUPS = frozenset({"HR_Admin", "Leadership"})
_GROUPS_CLAIM = "cognito:groups"


def _claims(event: Any) -> dict[str, Any] | None:
    """Verified JWT claims from the authorizer, or None when the event carries none."""
    try:
        claims = event["requestContext"]["authorizer"]["jwt"]["claims"]
    except (KeyError, TypeError):
        return None
    return claims if isinstance(claims, dict) and claims else None


def _clean(items: Any) -> set[str]:
    return {str(item).strip().strip("\"'") for item in items if str(item).strip().strip("\"'")}


def parse_groups(value: Any) -> set[str]:
    """Normalise the ``cognito:groups`` claim into a set of group names.

    API Gateway HTTP APIs deliver array claims as a string such as ``"[HR_Admin Leadership]"``
    (space separated, in brackets). A list, a JSON array string or a bare name are accepted too.
    Group names must not contain spaces. Anything unrecognised yields an empty set (fail closed).
    """
    if isinstance(value, (list, tuple)):
        return _clean(value)
    if not isinstance(value, str):
        return set()
    text = value.strip()
    if text.startswith("[") and text.endswith("]"):
        try:
            parsed = json.loads(text)
        except ValueError:
            parsed = None
        if isinstance(parsed, list):
            return _clean(parsed)
        text = text[1:-1]
    return _clean(re.split(r"[,\s]+", text))


def require_group(event: Any) -> dict[str, Any] | None:
    """Gate a handler on group membership.

    Returns ``None`` when the caller may proceed, otherwise a ready-to-return error response::

        denied = require_group(event)
        if denied:
            return denied

    401 ``unauthorized``: the event has no verified JWT claims.
    403 ``forbidden``: authenticated, but not in ``HR_Admin`` or ``Leadership``.
    Claims and group names are never logged.
    """
    claims = _claims(event)
    if claims is None:
        LOGGER.warning("request rejected: no JWT claims on event")
        return error("unauthorized", "Missing or invalid token", 401)
    if parse_groups(claims.get(_GROUPS_CLAIM)) & ALLOWED_GROUPS:
        return None
    LOGGER.warning("request rejected: caller is not in an allowed group")
    return error("forbidden", "Access requires the HR_Admin or Leadership group", 403)
