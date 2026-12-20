"""Request authority: an observation is evidence; only a validated authorization admits.

No GitHub login, comment body or reviewer text is ever treated as authority by itself.

Candidate 002 closes P-01.  The original had two gaps:

  * an ``Authorization`` was *publicly constructible*, so any caller could mint one with a
    type of its choosing, and
  * ``admit_authorized`` dropped the type at ``channel.admit``, so the capability never
    reached the ledger and no later effect was checked against it.

Both are fixed here:

  * an ``Authorization`` can only be minted inside ``authorize``; direct construction raises.
  * ``authorize`` requires a **trust anchor** -- an explicit, out-of-band record of what the
    user approved (request id, source review id, type, operations, targets).  Matching
    author login and a syntactically valid type are necessary but NEVER sufficient: prose in
    a same-login review cannot widen or invent authority.
  * the minted authorization carries operations, targets, the expected SHA and the stop
    binding into the ledger, where ``channel`` enforces them at every intent, marker and
    dispatch.

This is a fixture, not a live auth mechanism: the trust anchor is supplied by the test, no
credential is read, and nothing here contacts any service.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import channel as ch

REQUIRED_FIELDS = ("request_id", "source_review_id", "type", "author_login", "scope")
REQUIRED_SCOPE = ("expected_main_sha", "stop_after_report")
APPROVED_AUTHOR = "luminous419"
APPROVED_TYPES = {"READ_ONLY_ANALYSIS", "BOUNDED_DIRECT_DEVELOPMENT", "ORCHESTRATION_RUN",
                  "MERGE_ONLY", "REPORT_ONLY", "CONTROL_UPDATE", "VERIFY_ONLY",
                  "DESIGN_ONLY", "ISOLATED_PROTOTYPE_ONLY",
                  # Fixture-only, mirrored from channel.TYPE_OPERATIONS so the offline suite
                  # can drive a merge-shaped effect.  Not a Control Channel protocol type.
                  "PROTOTYPE_FIXTURE"}

_MINT = object()        # module-private: only authorize() holds it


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
    _mint: Any = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._mint is not _MINT:
            raise NotAuthorized(
                "AUTHORIZATION_NOT_MINTED:only authorize() can create an Authorization")


class TrustAnchor:
    """The explicit, out-of-band record of what the user actually approved.

    A request is authorised only if the anchor names it with exactly this source review,
    type, operations and targets.  The anchor is the authority; the review text is evidence.
    """

    def __init__(self, approvals: dict[str, dict[str, Any]]) -> None:
        self.approvals = {str(k): dict(v) for k, v in approvals.items()}

    def approval_for(self, request_id: str) -> dict[str, Any] | None:
        got = self.approvals.get(str(request_id))
        return dict(got) if got is not None else None


def authorize(candidate: dict[str, Any], *, expected_main_sha: str,
              trust_anchor: TrustAnchor | None = None) -> Authorization:
    for field_name in REQUIRED_FIELDS:
        if field_name not in candidate:
            raise Malformed(f"MISSING_FIELD:{field_name}")
    scope = candidate["scope"]
    if not isinstance(scope, dict):
        raise Malformed("SCOPE_NOT_OBJECT")
    for field_name in REQUIRED_SCOPE:
        if field_name not in scope:
            raise Malformed(f"MISSING_SCOPE_FIELD:{field_name}")
    if candidate["author_login"] != APPROVED_AUTHOR:
        raise NotAuthorized(f"AUTHOR:{candidate['author_login']}")
    if candidate["type"] not in APPROVED_TYPES:
        raise NotAuthorized(f"TYPE:{candidate['type']}")
    if scope["expected_main_sha"] != expected_main_sha:
        raise NotAuthorized(
            f"SHA_BINDING:{scope['expected_main_sha']}!={expected_main_sha}")
    if scope["stop_after_report"] is not True:
        raise NotAuthorized("STOP_BINDING_ABSENT")

    # P-01: login + well-formed type is necessary, never sufficient.
    if trust_anchor is None:
        raise NotAuthorized("NO_TRUST_ANCHOR:same-login prose does not authorize")
    approval = trust_anchor.approval_for(candidate["request_id"])
    if approval is None:
        raise NotAuthorized(f"NOT_APPROVED:{candidate['request_id']}")
    if int(approval["source_review_id"]) != int(candidate["source_review_id"]):
        raise NotAuthorized(
            f"APPROVAL_REVIEW_MISMATCH:{approval['source_review_id']}!="
            f"{candidate['source_review_id']}")
    if approval["type"] != candidate["type"]:
        raise NotAuthorized(
            f"APPROVAL_TYPE_MISMATCH:{approval['type']}!={candidate['type']}")

    approved_ops = set(approval.get("allowed_operations")
                       or ch.TYPE_OPERATIONS.get(candidate["type"], set()))
    type_ops = set(ch.TYPE_OPERATIONS.get(candidate["type"], set()))
    if not approved_ops <= type_ops:
        raise NotAuthorized(
            f"APPROVAL_WIDER_THAN_TYPE:{sorted(approved_ops - type_ops)}")
    requested_ops = scope.get("allowed_operations")
    if requested_ops is not None and not set(requested_ops) <= approved_ops:
        raise NotAuthorized(
            f"SCOPE_WIDER_THAN_APPROVAL:{sorted(set(requested_ops) - approved_ops)}")

    bound_scope = dict(scope)
    bound_scope["type"] = candidate["type"]
    bound_scope["allowed_operations"] = sorted(requested_ops or approved_ops)
    if approval.get("allowed_targets") is not None:
        bound_scope["allowed_targets"] = [dict(t) for t in approval["allowed_targets"]]
    return Authorization(request_id=str(candidate["request_id"]),
                         source_review_id=int(candidate["source_review_id"]),
                         type=str(candidate["type"]), scope=bound_scope, _mint=_MINT)


def grant_for(chan: ch.Channel, auth: Any) -> ch.Grant:
    """Mint the channel's admission grant from a validated Authorization (R-01).

    The binding is built here, from the approval, and the channel re-checks every field of
    it against its own identity.  There is no path from a bare scope dictionary to the
    ledger any more.
    """
    if not isinstance(auth, Authorization):
        raise NotAuthorized("NOT_AN_AUTHORIZATION:an observation does not authorize")
    if auth.scope.get("type") != auth.type:
        raise NotAuthorized("TYPE_NOT_BOUND_INTO_SCOPE")
    state = chan.snapshot()
    scope = auth.scope
    operations = sorted(set(scope.get("allowed_operations")
                            or ch.TYPE_OPERATIONS.get(auth.type, set())))
    targets = [dict(t) for t in (scope.get("allowed_targets")
                                 or [{"pr": int(state["channel"]["pr"])}])]
    sha = scope.get("expected_main_sha") or scope.get("sha")
    if not sha:
        raise NotAuthorized("NO_SHA_BINDING")
    binding = {
        "request_id": auth.request_id,
        "source_review_id": int(auth.source_review_id),
        "type": auth.type,
        "channel": {"repo": state["channel"]["repo"], "pr": int(state["channel"]["pr"])},
        "allowed_operations": operations,
        "allowed_targets": targets,
        "expected_main_sha": sha,
        "stop_after_report": True,
        "approval_digest": _approval_digest(auth, operations, targets, sha),
    }
    return ch.mint_grant(auth, binding)


def _approval_digest(auth: Authorization, operations, targets, sha: str) -> str:
    from store import digest_of
    return digest_of({"request_id": auth.request_id,
                      "source_review_id": int(auth.source_review_id),
                      "type": auth.type, "allowed_operations": list(operations),
                      "allowed_targets": [dict(t) for t in targets],
                      "expected_main_sha": sha})


def admit_authorized(chan: ch.Channel, fence: int, auth: Any, *,
                     owner_token: str | None = None) -> dict[str, Any]:
    """Only a minted Authorization admits, and the capability travels WITH it (P-01/R-01)."""
    grant = grant_for(chan, auth)
    return chan.admit(fence, auth.request_id, auth.source_review_id,
                      grant=grant, scope=auth.scope, owner_token=owner_token)


# Registered last, once ``Authorization`` exists: this module vouches for its own approvals
# and nothing else does (R-01).
ch.register_approval_verifier(lambda obj: isinstance(obj, Authorization))
