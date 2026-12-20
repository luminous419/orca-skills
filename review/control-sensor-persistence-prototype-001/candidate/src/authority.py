"""Request authority: an observation is evidence; only a validated authorization admits.

No GitHub login, comment body or reviewer text is ever treated as authority by itself.

Candidate 002 closed P-01: an ``Authorization`` can only be minted inside ``authorize``, and
``authorize`` requires a **trust anchor** -- an explicit, out-of-band record of what the user
approved.  Matching author login and a syntactically valid type are necessary but NEVER
sufficient: prose in a same-login review cannot widen or invent authority.

Candidate 004 closes R-01/G-1.  The gap candidate 003 still had was narrow but real: the
anchor bound ``allowed_targets`` only when it happened to declare them, ``grant_for``
substituted defaults (``or TYPE_OPERATIONS[...]``, ``or [{"pr": channel.pr}]``,
``expected_main_sha or scope["sha"]``) wherever the scope was silent, and the
``approval_digest`` was computed over the values ``grant_for`` had just derived -- so it was
self-consistent by construction and proved nothing about the anchor.  This version:

  * defines ONE canonical authorization projection (``CANONICAL_FIELDS``).  The anchor record
    is the only source of every authoritative field; the candidate request may restate them
    and is refused if it differs, but it can never supply or widen one.
  * distinguishes a MISSING field from an explicitly EMPTY capability, with distinct
    refusals, and has no defaults at all.
  * separates ``approval_baseline_sha`` (the state the approval was granted against) from
    ``target_head_sha`` (the head a state-changing effect may touch).
  * models expiry, revocation, a one-use nonce and the distinction between a standing SCOPE
    DELEGATION (a risk class the user pre-approved for an active work item) and the
    per-request IMMUTABLE ONE-USE GRANT minted from it.
  * seals the approval verifier after its single registration.

This is a FIXTURE, not a live auth mechanism.  The trust anchor is supplied by the test, no
credential, key or signature of any kind is read or created, nothing contacts any service,
and the "signature" and "revocation" checks below are behavioural fixtures -- they model what
an authenticated record would have to prove, and they are not a cryptographic or host-level
guarantee of anything.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import channel as ch
from store import digest_of

REQUIRED_FIELDS = ("request_id", "source_review_id", "type", "author_login", "scope")
REQUIRED_SCOPE = ("expected_main_sha", "stop_after_report")
APPROVED_AUTHOR = "luminous419"
APPROVED_TYPES = {"READ_ONLY_ANALYSIS", "BOUNDED_DIRECT_DEVELOPMENT", "ORCHESTRATION_RUN",
                  "MERGE_ONLY", "REPORT_ONLY", "CONTROL_UPDATE", "VERIFY_ONLY",
                  "DESIGN_ONLY", "ISOLATED_PROTOTYPE_ONLY",
                  # Fixture-only, mirrored from channel.TYPE_OPERATIONS so the offline suite
                  # can drive a merge-shaped effect.  Not a Control Channel protocol type.
                  "PROTOTYPE_FIXTURE"}

RISK_CLASSES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")

# R-01: the canonical authorization.  Authority is a function of exactly these fields, in
# this order, and of nothing else.  A field is never defaulted and never taken from a caller.
CANONICAL_FIELDS = ("request_id", "source_review_id", "predecessor_event_key", "type",
                    "repo", "control_pr", "work_pr", "allowed_operations",
                    "allowed_targets", "preconditions", "risk_class",
                    "approval_baseline_sha", "target_head_sha", "stop_after_report",
                    "expires_at", "nonce")

# Fields the anchor MUST declare.  ``target_head_sha`` is required only for SHA-bound
# operations and is checked separately, since a report-only approval pins no head.
ANCHOR_REQUIRED = tuple(f for f in CANONICAL_FIELDS if f != "target_head_sha")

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
    record: dict[str, Any] = field(default_factory=dict)
    _mint: Any = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._mint is not _MINT:
            raise NotAuthorized(
                "AUTHORIZATION_NOT_MINTED:only authorize() can create an Authorization")


def canonical_authorization(record: dict[str, Any]) -> dict[str, Any]:
    """The normalized projection every digest and every comparison is taken over."""
    canon: dict[str, Any] = {}
    for name in CANONICAL_FIELDS:
        value = record.get(name)
        if name in ("source_review_id", "control_pr", "work_pr"):
            canon[name] = int(value) if value is not None else None
        elif name == "allowed_operations":
            canon[name] = sorted(str(v) for v in (value or []))
        elif name == "allowed_targets":
            canon[name] = sorted((dict(t) for t in (value or [])),
                                 key=lambda t: digest_of(t))
        elif name == "preconditions":
            canon[name] = dict(value or {})
        else:
            canon[name] = value
    return canon


def canonical_digest(record: dict[str, Any]) -> str:
    return digest_of(canonical_authorization(record))


class TrustAnchor:
    """The explicit, out-of-band record of what the user actually approved.

    ``approvals`` maps a request id to its canonical authorization record.  ``revoked`` is the
    set of request ids whose approval has been withdrawn.  ``delegation`` is the standing
    scope delegation: the policy version, the active work item and the risk classes the user
    pre-approved for it.  A request whose risk class is outside the delegation needs
    ``explicit_approval`` on its own record.

    Nothing here is a credential.  The anchor is injected by the test.
    """

    def __init__(self, approvals: dict[str, dict[str, Any]], *,
                 revoked: set[str] | None = None,
                 delegation: dict[str, Any] | None = None) -> None:
        self.approvals = {str(k): dict(v) for k, v in approvals.items()}
        self.revoked = set(revoked or ())
        self.delegation = dict(delegation) if delegation else None

    def approval_for(self, request_id: str) -> dict[str, Any] | None:
        got = self.approvals.get(str(request_id))
        return dict(got) if got is not None else None

    def is_revoked(self, request_id: str) -> bool:
        return str(request_id) in self.revoked

    def as_record_source(self):
        """The channel's trusted record source (IR-001).

        Admission resolves the authoritative record from the APPROVER's own store rather than
        from whatever object the caller is carrying, so a caller that edits its copy -- and
        recomputes its digest to match -- no longer agrees with the approval.
        """
        def source(request_id: str):
            record = self.approval_for(request_id)
            if record is None or self.is_revoked(request_id):
                return None
            return canonical_authorization(record)
        return source


def _require_declared(record: dict[str, Any], names) -> None:
    """R-01: missing and explicitly empty are DIFFERENT refusals, and both refuse."""
    for name in names:
        if name not in record:
            raise NotAuthorized(f"APPROVAL_FIELD_MISSING:{name}")
        value = record[name]
        if value is None:
            raise NotAuthorized(f"APPROVAL_FIELD_MISSING:{name}")
        if isinstance(value, (list, tuple, dict, str)) and len(value) == 0:
            if name in ("allowed_operations", "allowed_targets"):
                raise NotAuthorized(
                    f"APPROVAL_EMPTY_CAPABILITY:{name}:an empty capability cannot act")
            if name == "preconditions":
                continue                      # an empty precondition set is meaningful
            raise NotAuthorized(f"APPROVAL_FIELD_EMPTY:{name}")


def authorize(candidate: dict[str, Any], *, expected_main_sha: str,
              trust_anchor: TrustAnchor | None = None,
              now: float | None = None) -> Authorization:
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
    record = trust_anchor.approval_for(candidate["request_id"])
    if record is None:
        raise NotAuthorized(f"NOT_APPROVED:{candidate['request_id']}")
    if trust_anchor.is_revoked(candidate["request_id"]):
        raise NotAuthorized(f"APPROVAL_REVOKED:{candidate['request_id']}")

    _require_declared(record, ANCHOR_REQUIRED)

    # The record is the authority, so the request may only RESTATE it.
    if str(record["request_id"]) != str(candidate["request_id"]):
        raise NotAuthorized(
            f"APPROVAL_REQUEST_MISMATCH:{record['request_id']}!={candidate['request_id']}")
    if int(record["source_review_id"]) != int(candidate["source_review_id"]):
        raise NotAuthorized(
            f"APPROVAL_REVIEW_MISMATCH:{record['source_review_id']}!="
            f"{candidate['source_review_id']}")
    if record["type"] != candidate["type"]:
        raise NotAuthorized(
            f"APPROVAL_TYPE_MISMATCH:{record['type']}!={candidate['type']}")
    if record["approval_baseline_sha"] != expected_main_sha:
        raise NotAuthorized(
            f"APPROVAL_BASELINE_DRIFT:{record['approval_baseline_sha']}!={expected_main_sha}")
    if record["risk_class"] not in RISK_CLASSES:
        raise NotAuthorized(f"APPROVAL_RISK_CLASS_UNKNOWN:{record['risk_class']!r}")
    if record["stop_after_report"] is not True:
        raise NotAuthorized("APPROVAL_STOP_ABSENT")

    approved_ops = set(record["allowed_operations"])
    type_ops = set(ch.TYPE_OPERATIONS.get(candidate["type"], set()))
    if not approved_ops <= type_ops:
        raise NotAuthorized(
            f"APPROVAL_WIDER_THAN_TYPE:{sorted(approved_ops - type_ops)}")
    # A SHA-bound operation must have a target head declared for it, and the head is NOT the
    # baseline: approving work against a baseline never approves touching a moved head.
    if approved_ops & ch.SHA_BOUND_OPERATIONS and not record.get("target_head_sha"):
        raise NotAuthorized(
            "APPROVAL_TARGET_HEAD_ABSENT:a state-changing operation must name its head")
    for target in record["allowed_targets"]:
        if not isinstance(target, dict) or not target:
            raise NotAuthorized(f"APPROVAL_TARGET_NOT_A_RECORD:{target!r}")

    # A request the caller tried to widen is refused, whichever direction it widened in --
    # including when the anchor does list explicit targets.
    for name, value in (("allowed_operations", scope.get("allowed_operations")),
                        ("allowed_targets", scope.get("allowed_targets"))):
        if value is None:
            continue
        canon_scope = canonical_authorization({name: value})[name]
        canon_record = canonical_authorization({name: record[name]})[name]
        if canon_scope != canon_record:
            raise NotAuthorized(f"SCOPE_NOT_THE_APPROVAL:{name}")

    # Standing delegation versus explicit per-request approval.
    delegation = trust_anchor.delegation
    if delegation is not None:
        auto = set(delegation.get("auto_risk_classes") or ())
        if record["risk_class"] not in auto and not record.get("explicit_approval"):
            raise NotAuthorized(
                f"RISK_CLASS_NEEDS_EXPLICIT_APPROVAL:{record['risk_class']}")
        if delegation.get("active_work") and record.get("active_work") not in (
                None, delegation["active_work"]):
            raise NotAuthorized(
                f"OUTSIDE_ACTIVE_WORK:{record.get('active_work')!r}")
    elif not record.get("explicit_approval"):
        raise NotAuthorized(
            "NO_DELEGATION_AND_NO_EXPLICIT_APPROVAL")

    if now is not None and float(record["expires_at"]) <= float(now):
        raise NotAuthorized(
            f"APPROVAL_EXPIRED:{record['expires_at']}<={now}")

    bound_scope = dict(scope)
    bound_scope["type"] = candidate["type"]
    bound_scope["allowed_operations"] = sorted(approved_ops)
    bound_scope["allowed_targets"] = [dict(t) for t in record["allowed_targets"]]
    return Authorization(request_id=str(candidate["request_id"]),
                         source_review_id=int(candidate["source_review_id"]),
                         type=str(candidate["type"]), scope=bound_scope,
                         record=canonical_authorization(record), _mint=_MINT)


def grant_for(chan: ch.Channel, auth: Any) -> ch.Grant:
    """Mint the channel's admission grant from the CANONICAL RECORD (R-01).

    Every field comes from the record; there are no defaults, no caller-selected
    identifiers, and the digest is taken over the record rather than over values minted here,
    so it is something the channel can independently recompute.
    """
    if not isinstance(auth, Authorization):
        raise NotAuthorized("NOT_AN_AUTHORIZATION:an observation does not authorize")
    if auth.scope.get("type") != auth.type:
        raise NotAuthorized("TYPE_NOT_BOUND_INTO_SCOPE")
    record = dict(auth.record)
    if not record:
        raise NotAuthorized("AUTHORIZATION_CARRIES_NO_RECORD")
    binding = {name: record[name] for name in CANONICAL_FIELDS}
    binding["approval_digest"] = canonical_digest(record)
    return ch.mint_grant(auth, binding)


def admit_authorized(chan: ch.Channel, fence: int, auth: Any, *,
                     trust_anchor: TrustAnchor | None = None,
                     owner_token: str | None = None) -> dict[str, Any]:
    """Only a minted Authorization admits, and the capability travels WITH it (P-01/R-01).

    IR-001: when the approver's anchor is supplied it is installed as the channel's trusted
    record source, so admission verifies against the approval itself and not against the
    caller's copy of it.
    """
    if trust_anchor is not None and hasattr(chan, "register_record_source"):
        chan.register_record_source(trust_anchor.as_record_source())
    grant = grant_for(chan, auth)
    return chan.admit(fence, auth.request_id, auth.source_review_id,
                      grant=grant, scope=auth.scope, owner_token=owner_token)


def _vouch(obj: Any) -> dict[str, Any] | None:
    """The verifier the channel calls.  It returns the CANONICAL RECORD of an approval this
    module minted, and ``None`` for anything else, so the channel can recompute the digest
    itself instead of trusting a caller-supplied one."""
    if not isinstance(obj, Authorization):
        return None
    return dict(obj.record)


# Registered last, once ``Authorization`` exists: this module vouches for its own approvals
# and nothing else does.  The registration is sealed (R-01), so no later caller can swap the
# verifier for one that vouches for everything.
ch.register_approval_verifier(_vouch)
