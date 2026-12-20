"""Request authority: an observation is evidence; only a validated authorization admits.

No GitHub login, comment body or reviewer text is ever treated as authority by itself.  An
``Authorization`` can only be built from a candidate that carries every binding field, and
``admit_authorized`` refuses anything that is not an ``Authorization`` instance, so an
observation cannot be passed in by accident.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import channel as ch

REQUIRED_FIELDS = ("request_id", "source_review_id", "type", "author_login", "scope")
REQUIRED_SCOPE = ("expected_main_sha", "stop_after_report")
APPROVED_AUTHOR = "luminous419"
APPROVED_TYPES = {"READ_ONLY_ANALYSIS", "BOUNDED_DIRECT_DEVELOPMENT", "ORCHESTRATION_RUN",
                  "MERGE_ONLY", "REPORT_ONLY", "CONTROL_UPDATE", "VERIFY_ONLY",
                  "DESIGN_ONLY", "ISOLATED_PROTOTYPE_ONLY"}


class Malformed(ValueError):
    pass


class NotAuthorized(ValueError):
    pass


@dataclass(frozen=True)
class Authorization:
    request_id: str
    source_review_id: int
    type: str
    scope: dict[str, Any]


def authorize(candidate: dict[str, Any], *, expected_main_sha: str) -> Authorization:
    for field in REQUIRED_FIELDS:
        if field not in candidate:
            raise Malformed(f"MISSING_FIELD:{field}")
    scope = candidate["scope"]
    if not isinstance(scope, dict):
        raise Malformed("SCOPE_NOT_OBJECT")
    for field in REQUIRED_SCOPE:
        if field not in scope:
            raise Malformed(f"MISSING_SCOPE_FIELD:{field}")
    if candidate["author_login"] != APPROVED_AUTHOR:
        raise NotAuthorized(f"AUTHOR:{candidate['author_login']}")
    if candidate["type"] not in APPROVED_TYPES:
        raise NotAuthorized(f"TYPE:{candidate['type']}")
    if scope["expected_main_sha"] != expected_main_sha:
        raise NotAuthorized(
            f"SHA_BINDING:{scope['expected_main_sha']}!={expected_main_sha}")
    if scope["stop_after_report"] is not True:
        raise NotAuthorized("STOP_BINDING_ABSENT")
    return Authorization(request_id=str(candidate["request_id"]),
                         source_review_id=int(candidate["source_review_id"]),
                         type=str(candidate["type"]), scope=dict(scope))


def admit_authorized(chan: ch.Channel, fence: int, auth: Any) -> dict[str, Any]:
    """Only an Authorization admits.  An observation dict is refused by type."""
    if not isinstance(auth, Authorization):
        raise NotAuthorized("NOT_AN_AUTHORIZATION:an observation does not authorize")
    return chan.admit(fence, auth.request_id, auth.source_review_id, scope=auth.scope)
