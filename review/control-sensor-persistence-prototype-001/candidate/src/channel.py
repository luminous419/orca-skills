"""Stages 2 and 3: request/effect ledger, claim-before-issue, lease with fencing.

Isolated non-authoritative prototype.  No network, no credentials, no product import.

Invariants enforced here, each with a test:

  I1  every mutation happens inside the single critical section, as
      lock -> read -> validate -> check fence -> conditional transition -> commit -> unlock.
  I2  a write is applied only if the writer's fence equals the stored owner fence.
  I3  takeover installs a strictly greater fence in the same transaction as the new claimant.
  I4  at most one non-terminal request exists at any time.
  I5  channel_state != "active" forbids admission AND forbids issuing any effect.
  I6  an effect with issue_attempted=True and no positive confirmation is
      "issued_or_uncertain" forever; negative probes NEVER promote it.
  I7  while any effect is issued_or_uncertain the channel is halted_unknown_effect and NO
      owner, including a freshly promoted one, may issue any effect.
  I8  an observation never authorises anything and never becomes "completed".

Candidate 002 adds the invariants the independent review proved were missing:

  I9   (P-01) the admitted request carries an IMMUTABLE authorization block -- type, exact
       channel, allowed operations, allowed targets, expected SHA, stop binding -- and every
       intent, marker and dispatch is checked against it.  A VERIFY_ONLY request can never
       merge, and no effect may touch a target the authorization does not name.
  I10  (P-02) request states form a finite machine; terminal states are immutable; a request
       cannot be completed while any effect is unresolved; and no effect may be recorded,
       marked or dispatched for a terminal request.
  I11  (P-03) request_id <-> source_review_id is one-to-one in BOTH directions, enforced
       atomically inside the transaction, for live and terminal requests alike.
  I12  (P-04) a probe only confirms on COMPLETE evidence whose marker, operation and target
       match the effect exactly and whose provenance is recorded; anything partial,
       mismatched or unrelated leaves the effect uncertain or makes it conflicting.
  I13  (P-05) a conflict is STICKY.  No later positive result clears it; only an explicit
       recorded human reconciliation can, and until then nothing may mutate.
  I14  (P-08) authority-sensitive calls require a live lease AND the owner's lease token, not
       a matching fence alone; renewal after expiry is refused and the owner must re-claim.
  I15  (P-10) effect identity is CANONICAL -- derived from operation, target, marker and
       expected state -- so a caller cannot obtain a second dispatch of the same logical
       effect by choosing a different effect_id.

Candidate 003 answers the second independent review (R-01 .. R-06):

  I16  (R-01) admission REQUIRES a minted approval grant.  A scope dictionary alone no longer
       admits anything: the grant must be vouched for by the registered approval verifier and
       its binding must match this channel, this request, this source review, the approved
       type, the explicit operations and targets, the applicable SHA and the STOP condition.
       The SHA is then ENFORCED at every effect boundary, not merely stored.
  I17  (R-02) probe evidence must be complete and fully attributed: the artifact carries the
       operation and every target key explicitly, provenance is a structured record, the
       probe names the effect's current attempt, and declared preconditions must match.  A
       missing field is a missing proof, and reconciliation cannot accept incomplete evidence.
  I18  (R-03) the recovery gate is never cleared for an UNFULFILLED SAFETY TRANSITION, even
       when the failure happened before the first replace.
  I19  (R-04) recovery from state loss requires reconciled request records carrying their real
       source review ids; both directions of the identity index are rebuilt, and anything
       partial or self-contradictory stays fail-closed.
  I20  (R-05) owner authentication: an authority-expanding or dispatch-capable transition
       (admission, request transitions, intent, the issue marker, quiesce and freeze) needs
       the owner's lease token, not just a live fence.  A process that never claimed holds no
       token and can do none of them.  The narrow exception is deliberate: the
       authority-REDUCING and reconciliation paths -- halt, probe records, not-issued,
       definitive rejection and conflict reconciliation -- need a live lease and the right
       fence but no token, so a restarted owner can still resolve uncertainty it caused
       instead of being locked out of its own cleanup.
  I21  (R-06) dispatch is bound to the exact committed attempt: the effect must still be the
       canonical owner of its operation identity, must be marked for THIS attempt, and must not
       be confirmed, conflicting or superseded.  This narrows the window; it does NOT close the
       unavoidable race between a local check and an external call.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from store import DurableDocument, StoreError, digest_of

ACTIVE = "active"
QUIESCING = "quiescing"
FROZEN = "frozen"
HALTED = "halted"
HALTED_UNKNOWN_EFFECT = "halted_unknown_effect"

TERMINAL_REQUEST_STATES = {"completed", "blocked_for_human", "failed", "not_a_request"}

# I10: the finite request machine.  Anything not listed is not a transition.
REQUEST_STATES = {"claimed", "in_progress", "reporting"} | TERMINAL_REQUEST_STATES
REQUEST_TRANSITIONS = {
    "claimed": {"in_progress", "blocked_for_human", "failed", "not_a_request"},
    "in_progress": {"reporting", "blocked_for_human", "failed"},
    "reporting": {"completed", "blocked_for_human", "failed"},
}

# effect outcomes
CONFIRMED = "confirmed"
NOT_ISSUED_PROVEN = "not_issued_proven"
DEFINITIVELY_REJECTED = "definitively_rejected"
ISSUED_OR_UNCERTAIN = "issued_or_uncertain"
CONFLICTING = "conflicting"
PENDING = "pending"

FRESH_EFFECT_ALLOWED_FROM = {NOT_ISSUED_PROVEN, DEFINITIVELY_REJECTED}
RESOLVED_OUTCOMES = {CONFIRMED, NOT_ISSUED_PROVEN, DEFINITIVELY_REJECTED}

# I9: what each request type is allowed to do.  A type is a CAPABILITY, not a label, and the
# table is the only place a capability can come from.  Prose in a review never widens it.
TYPE_OPERATIONS = {
    "READ_ONLY_ANALYSIS": {"report_comment"},
    "VERIFY_ONLY": {"report_comment"},
    "DESIGN_ONLY": {"report_comment"},
    "REPORT_ONLY": {"report_comment"},
    "ISOLATED_PROTOTYPE_ONLY": {"report_comment"},
    "BOUNDED_DIRECT_DEVELOPMENT": {"report_comment", "push_branch", "open_pr"},
    "ORCHESTRATION_RUN": {"report_comment", "push_branch", "open_pr"},
    "CONTROL_UPDATE": {"report_comment"},
    "MERGE_ONLY": {"report_comment", "merge"},
    # Fixture-only.  It exists so the offline suite can drive BOTH a comment effect and a
    # merge-shaped effect through one request; it is not a Control Channel protocol type and
    # carries no authority anywhere outside these tests.
    "PROTOTYPE_FIXTURE": {"report_comment", "pr_merge"},
}


class ChannelError(Exception):
    pass


class NoApproval(ChannelError):
    """I16: admission without a verified approval grant, or with one that does not bind."""


class FenceStale(ChannelError):
    """The writer is not the owner any more.  It must write nothing."""


class LeaseHeld(ChannelError):
    """Another owner's lease is live; takeover is not eligible."""


class MutationForbidden(ChannelError):
    """An unresolved effect, or a non-active channel, blocks mutation for every owner."""


class NotActive(MutationForbidden):
    """The channel state itself forbids the operation.  A kind of MutationForbidden, so a
    caller that asks "may I mutate?" gets one answer regardless of which rule refused."""


class LeaseExpired(MutationForbidden):
    """I14: the fence still matches but the lease is not live, so this owner has no
    authority.  Also a MutationForbidden, for the same single-answer reason."""


class OutOfScope(MutationForbidden):
    """I9: the admitted authorization does not permit this operation or this target."""


class InvalidTransition(MutationForbidden):
    """I10: not a legal move in the request state machine, or a terminal state."""


class AlreadyAdmitted(ChannelError):
    pass


class IdentityReused(ChannelError):
    """I11: this source review already authorised a different request, or vice versa."""


class NotOwner(MutationForbidden):
    """I20: the caller did not authenticate as the current owner of the lease."""


class StaleApprovalSha(MutationForbidden):
    """I16: the approval, or the effect, is pinned to a SHA this session is not running."""


class AttemptMismatch(MutationForbidden):
    """I21: the dispatch does not correspond to the attempt the ledger committed."""


class ConflictUnresolved(MutationForbidden):
    """I13: a conflicting effect stands and only an explicit reconciliation can clear it."""


class Clock:
    def time(self) -> float:
        return time.time()


class ManualClock:
    def __init__(self, now: float = 1000.0) -> None:
        self.now = now

    def time(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


def _empty(repo: str, pr: int) -> dict[str, Any]:
    return {
        "channel": {"repo": repo, "pr": pr},
        "channel_state": ACTIVE,
        "owner": {"owner_id": "", "claimant_id": "", "fence": 0, "lease_token": "",
                  "acquired_at": 0.0, "renewed_at": 0.0, "lease_seconds": 0.0},
        "requests": {},
        "review_index": {},          # I11: source_review_id -> request_id, both directions
        "boot_at": 0.0,
    }


_GRANT_MINT = object()
_APPROVAL_VERIFIER: Any = None

GRANT_FIELDS = ("request_id", "source_review_id", "type", "channel", "allowed_operations",
                "allowed_targets", "expected_main_sha", "stop_after_report",
                "approval_digest")

# Operations whose effect MUST pin the state it was approved against.  A merge approved for
# one head is not approved for another, so the precondition is mandatory, not decorative.
SHA_BOUND_OPERATIONS = {"merge", "pr_merge"}


def register_approval_verifier(verifier) -> None:
    """Installed by the authority module at import time.

    Fail closed by construction: with no verifier installed, nothing can be admitted, so a
    tree that forgets to load its authority module cannot accidentally run unauthorised.
    """
    global _APPROVAL_VERIFIER
    _APPROVAL_VERIFIER = verifier


@dataclass(frozen=True)
class Grant:
    """The admission token.  Only ``mint_grant`` can build one (I16)."""

    binding: dict[str, Any]
    _mint: Any = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._mint is not _GRANT_MINT:
            raise NoApproval("GRANT_NOT_MINTED:a scope dictionary does not approve anything")


def mint_grant(approval: Any, binding: dict[str, Any]) -> Grant:
    """Mint an admission grant from an approval the registered verifier vouches for.

    ``approval`` is whatever the authority module validated (its own mint-guarded
    ``Authorization``).  This module never inspects review prose and never decides authority
    itself; it refuses to act without a verifier and without a complete binding.
    """
    if _APPROVAL_VERIFIER is None:
        raise NoApproval("NO_APPROVAL_VERIFIER_REGISTERED")
    if not _APPROVAL_VERIFIER(approval):
        raise NoApproval(f"APPROVAL_NOT_VOUCHED:{type(approval).__name__}")
    for field_name in GRANT_FIELDS:
        if binding.get(field_name) in (None, "", [], {}):
            raise NoApproval(f"BINDING_INCOMPLETE:{field_name}")
    if binding["stop_after_report"] is not True:
        raise NoApproval("BINDING_STOP_ABSENT")
    return Grant(binding=dict(binding), _mint=_GRANT_MINT)


def canonical_effect_key(kind: str, target: dict[str, Any],
                         expected_state: dict[str, Any],
                         preconditions: dict[str, Any] | None = None) -> str:
    """I15/I21: the identity of a logical effect, independent of any caller-chosen id.

    Only the SEMANTIC fields take part: the operation, the target, the marker the effect
    will carry, the state it expects, and the preconditions it is pinned to.  Artifact ids,
    attempt ids, timestamps and any other caller metadata are deliberately excluded, so
    decorating a request cannot buy a second logical effect.
    """
    return digest_of({"kind": kind,
                      "target": dict(target),
                      "marker": expected_state.get("marker"),
                      "state": expected_state.get("state"),
                      "preconditions": dict(preconditions or {})})


class Channel:
    """All coupled state lives in ONE document, so there is no multi-document write."""

    def __init__(self, doc: DurableDocument, *, clock: Any | None = None,
                 lease_seconds: float = 60.0, boot_at: float = 0.0,
                 expected_main_sha: str | None = None) -> None:
        self.doc = doc
        self.clock = clock or Clock()
        self.lease_seconds = lease_seconds
        self.boot_at = boot_at
        # I16: the SHA this session was started against.  A grant pinned to anything else is
        # stale and is refused at admission; effects pinned to anything else are refused at
        # every boundary.
        self.expected_main_sha = expected_main_sha
        # I20: the lease token this process holds, set by its own successful claim.  A
        # process that never claimed holds nothing and can therefore do nothing.
        self.held_token: str | None = None

    # -- transaction -------------------------------------------------------
    def _txn(self, mutate, *, fence: int | None = None, require_active: bool = False,
             owner_token: str | None = None, require_live_lease: bool = False,
             require_owner_auth: bool = False):
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            if fence is not None and int(state["owner"]["fence"]) != int(fence):
                raise FenceStale(
                    f"FENCE_STALE:writer={fence} stored={state['owner']['fence']}")
            if require_live_lease and fence is not None:
                # I14: a matching fence is NOT authority.  The lease must be live.
                if not self.lease_live(state):
                    raise LeaseExpired(
                        f"LEASE_NOT_LIVE:owner={state['owner']['owner_id']!r} "
                        f"fence={state['owner']['fence']}")
            if require_owner_auth:
                # I20 (R-05): an authority-expanding or dispatch-capable transition must
                # authenticate the owner.  The token is the one this process was given by its
                # own claim, unless the caller passes one explicitly; either way it must equal
                # the stored token.  Omission is not permission.
                presented = owner_token if owner_token is not None else self.held_token
                if not presented:
                    raise NotOwner(
                        "OWNER_TOKEN_ABSENT:a live fence alone is not authentication")
                if presented != state["owner"]["lease_token"]:
                    raise NotOwner("OWNER_TOKEN_MISMATCH")
            elif owner_token is not None and owner_token != state["owner"]["lease_token"]:
                raise NotOwner("OWNER_TOKEN_MISMATCH")
            if require_active and state["channel_state"] != ACTIVE:
                raise NotActive(f"CHANNEL_STATE:{state['channel_state']}")
            new = mutate(dict(state))
            if new is None:
                return state
            return self.doc.commit(new, previous=state)

    def snapshot(self) -> dict[str, Any]:
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            return state

    # -- initialisation ----------------------------------------------------
    def initialize(self, repo: str, pr: int) -> dict[str, Any]:
        """A bare directory may be initialised.  A directory whose identity watermark proves
        a store existed may NOT: ``doc.read()`` raises ``StateLost`` and stays raising until
        an explicit ``reinitialize_after_loss`` (P-07)."""
        with self.doc.section.locked():
            if self.doc.read() is not None:          # raises StateLost / RecoveryRequired
                raise ChannelError("ALREADY_INITIALISED")
            payload = _empty(repo, pr)
            payload["boot_at"] = self.boot_at
            return self.doc.commit(payload, previous=None)

    def reinitialize_after_loss(self, repo: str, pr: int, *,
                                reconciliation: dict[str, Any]) -> dict[str, Any]:
        """The ONLY route out of state loss, and never a silent one (P-07).

        It requires an explicit human reconciliation record, it refuses to proceed unless the
        surviving identity watermark matches this channel, and it continues the fence strictly
        ABOVE the watermark so a fence can never be reused or replayed (no ABA).  The history
        it cannot recover is recorded as lost rather than assumed empty.
        """
        with self.doc.section.locked():
            identity = self.doc.read_identity()
            if identity is None:
                raise StoreError("NO_IDENTITY_WATERMARK:nothing proves this store existed")
            for field in ("decided_by", "decision", "evidence", "reconciled_requests"):
                if not reconciliation.get(field):
                    raise StoreError(f"RECONCILIATION_INCOMPLETE:{field}")
            # I19 (R-04): the reconciled history has to carry REAL identity.  A list of bare
            # request ids is not a history: each record must name its source review and the
            # terminal state it reached, with evidence, so both directions of the identity
            # index can be rebuilt and nothing can be replayed under a placeholder.
            records = reconciliation["reconciled_requests"]
            if not isinstance(records, (list, tuple)) or not all(
                    isinstance(r, dict) for r in records):
                raise StoreError(
                    "RECONCILIATION_HISTORY_NOT_RECORDS:request ids alone are not a history")
            seen_reviews: dict[str, str] = {}
            for record in records:
                for field in ("request_id", "source_review_id", "final_state", "evidence"):
                    if record.get(field) in (None, "", [], {}):
                        raise StoreError(
                            f"RECONCILIATION_RECORD_INCOMPLETE:{record.get('request_id')}:{field}")
                if record["final_state"] not in TERMINAL_REQUEST_STATES:
                    raise StoreError(
                        f"RECONCILIATION_RECORD_NOT_TERMINAL:{record['request_id']}:"
                        f"{record['final_state']}")
                key = str(int(record["source_review_id"]))
                if key in seen_reviews and seen_reviews[key] != record["request_id"]:
                    raise StoreError(
                        f"RECONCILIATION_IDENTITY_CONFLICT:{key} claimed by "
                        f"{seen_reviews[key]} and {record['request_id']}")
                seen_reviews[key] = record["request_id"]
            if reconciliation["decision"] != "accept_state_loss":
                raise StoreError(f"RECONCILIATION_REFUSED:{reconciliation['decision']}")
            declared = identity.get("channel") or {}
            if declared and (declared.get("repo") != repo or int(declared.get("pr", -1)) != pr):
                raise StoreError(f"IDENTITY_CHANNEL_MISMATCH:{declared}")
            if self.doc.current.exists():
                raise ChannelError("STATE_PRESENT_NOT_A_LOSS")
            payload = _empty(repo, pr)
            payload["boot_at"] = self.boot_at
            payload["owner"] = dict(payload["owner"])
            # continue strictly above the watermark: no fence is ever reused
            payload["owner"]["fence"] = int(identity["high_fence"])
            payload["lineage_root"] = {
                "reason": "reconciled_state_loss",
                "decided_by": reconciliation["decided_by"],
                "watermark": {"high_fence": int(identity["high_fence"]),
                              "high_generation": int(identity.get("high_generation", 0))},
            }
            payload["lost_history"] = {
                "reconciled_at": self.clock.time(),
                "decided_by": reconciliation["decided_by"],
                "evidence": reconciliation["evidence"],
                "reconciled_requests": list(reconciliation["reconciled_requests"]),
                "note": "requests before the loss are unrecoverable and are NOT assumed absent",
            }
            # A request known to have existed stays blocked from re-admission, and keeps its
            # REAL source review id so the reverse index below actually binds (I19).
            payload["requests"] = {
                str(r["request_id"]): {
                    "source_review_id": int(r["source_review_id"]),
                    "state": r["final_state"],
                    "scope": {}, "claimed_by": "", "claimed_fence": 0,
                    "claimed_at": self.clock.time(), "effects": {}, "effect_keys": {},
                    "authorization": {},
                    "reconciled": {"evidence": r["evidence"],
                                   "decided_by": reconciliation["decided_by"]},
                    "note": "reconstructed from an explicit reconciliation, not from state"}
                for r in records}
            payload["review_index"] = {str(int(r["source_review_id"])): str(r["request_id"])
                                       for r in records}
            return self.doc.commit(
                payload, previous=None,
                start_generation=int(identity.get("high_generation", 0)) + 1)

    # -- ownership ---------------------------------------------------------
    def lease_live(self, state: dict[str, Any]) -> bool:
        owner = state["owner"]
        if not owner["owner_id"]:
            return False
        if owner["renewed_at"] < self.boot_at:
            return False            # predates boot: lapsed-but-unproven, never "alive"
        return (self.clock.time() - owner["renewed_at"]) < owner["lease_seconds"]

    def claim(self, owner_id: str) -> dict[str, Any]:
        """Takeover installs a strictly greater fence in the same transaction (I3)."""
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            if self.lease_live(state):
                raise LeaseHeld(f"LEASE_HELD_BY:{state['owner']['owner_id']}")
            now = self.clock.time()
            new = dict(state)
            new["owner"] = {
                "owner_id": owner_id,
                "claimant_id": f"{owner_id}:{uuid.uuid4().hex[:8]}",
                "fence": int(state["owner"]["fence"]) + 1,
                "lease_token": uuid.uuid4().hex,
                "acquired_at": now,
                "renewed_at": now,
                "lease_seconds": self.lease_seconds,
            }
            committed = self.doc.commit(new, previous=state)
            self.held_token = committed["owner"]["lease_token"]    # I20
            return committed

    def renew(self, fence: int, *, owner_token: str | None = None) -> dict[str, Any]:
        """I14: renewal is only for a LIVE lease.  An expired owner must re-claim, which
        installs a new fence, rather than quietly extending authority it no longer has."""
        def mutate(state):
            state["owner"] = dict(state["owner"])
            state["owner"]["renewed_at"] = self.clock.time()
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

    # -- requests ----------------------------------------------------------
    def _authorization_block(self, state: dict[str, Any], request_id: str, review_id: int,
                             binding: dict[str, Any]) -> dict[str, Any]:
        """I9/I16: the immutable authorization every later effect is checked against.

        It is copied from the VERIFIED GRANT, not from a caller-supplied scope, so the
        ledger cannot carry a capability nobody approved.
        """
        channel = state["channel"]
        return {
            "request_id": request_id,
            "source_review_id": int(review_id),
            "type": binding["type"],
            "channel": {"repo": channel["repo"], "pr": int(channel["pr"])},
            "allowed_operations": sorted(binding["allowed_operations"]),
            "allowed_targets": [dict(t) for t in binding["allowed_targets"]],
            "expected_main_sha": binding["expected_main_sha"],
            "stop_after_report": True,
            "approval_digest": binding["approval_digest"],
        }

    def _check_grant(self, state: dict[str, Any], grant: Any, request_id: str,
                     review_id: int) -> dict[str, Any]:
        """I16: the grant is the authority, and it must bind to exactly this admission."""
        if not isinstance(grant, Grant):
            raise NoApproval(
                f"NOT_A_GRANT:{type(grant).__name__}:admission needs a minted approval")
        b = grant.binding
        if str(b["request_id"]) != str(request_id):
            raise NoApproval(f"GRANT_REQUEST_MISMATCH:{b['request_id']}!={request_id}")
        if int(b["source_review_id"]) != int(review_id):
            raise NoApproval(
                f"GRANT_REVIEW_MISMATCH:{b['source_review_id']}!={review_id}")
        chan = state["channel"]
        if (b["channel"].get("repo") != chan["repo"]
                or int(b["channel"].get("pr", -1)) != int(chan["pr"])):
            raise NoApproval(f"GRANT_CHANNEL_MISMATCH:{b['channel']}!={chan}")
        if b["type"] not in TYPE_OPERATIONS:
            raise NoApproval(f"GRANT_UNKNOWN_TYPE:{b['type']!r}")
        if not set(b["allowed_operations"]) <= set(TYPE_OPERATIONS[b["type"]]):
            raise OutOfScope(
                "GRANT_WIDER_THAN_TYPE:"
                f"{sorted(set(b['allowed_operations']) - set(TYPE_OPERATIONS[b['type']]))}")
        if self.expected_main_sha is not None and b["expected_main_sha"] != self.expected_main_sha:
            raise StaleApprovalSha(
                f"GRANT_SHA_STALE:{b['expected_main_sha']}!={self.expected_main_sha}")
        return dict(b)

    def admit(self, fence: int, request_id: str, review_id: int, *,
              scope: dict[str, Any] | None = None, grant: Any = None,
              owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            binding = self._check_grant(state, grant, request_id, review_id)
            reqs = dict(state["requests"])
            index = dict(state.get("review_index") or {})
            existing = reqs.get(request_id)
            if existing is not None:
                if int(existing["source_review_id"]) != int(review_id):
                    raise AlreadyAdmitted(
                        f"CONFLICTING_IDENTITY:{request_id}:{existing['source_review_id']}!={review_id}")
                raise AlreadyAdmitted(f"ALREADY_SEEN:{request_id}:{existing['state']}")
            # I11: the reverse direction, which the original never checked.  One source
            # review authorises exactly one request, for ever, terminal or not.
            bound = index.get(str(int(review_id)))
            if bound is not None and bound != request_id:
                raise IdentityReused(
                    f"REVIEW_ALREADY_AUTHORISED:{review_id}->{bound}, not {request_id}")
            for rid, rec in reqs.items():
                if rec["state"] not in TERMINAL_REQUEST_STATES:
                    raise AlreadyAdmitted(f"NON_TERMINAL_PRESENT:{rid}")
            auth = self._authorization_block(state, request_id, review_id, binding)
            reqs[request_id] = {
                "source_review_id": int(review_id),
                "state": "claimed",
                "scope": dict(scope if scope is not None else binding),
                "authorization": auth,                 # I9: immutable from here on
                "claimed_by": state["owner"]["claimant_id"],
                "claimed_fence": int(state["owner"]["fence"]),
                "claimed_at": self.clock.time(),
                "effects": {},
                "effect_keys": {},                     # I15: canonical key -> effect_id
            }
            index[str(int(review_id))] = request_id
            state["requests"] = reqs
            state["review_index"] = index
            return state
        return self._txn(mutate, fence=fence, require_active=True, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    def set_request_state(self, fence: int, request_id: str, value: str, *,
                          owner_token: str | None = None) -> dict[str, Any]:
        """I10: a finite machine, not an assignment."""
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id])
            current = rec["state"]
            if value not in REQUEST_STATES:
                raise InvalidTransition(f"UNKNOWN_REQUEST_STATE:{value!r}")
            if current in TERMINAL_REQUEST_STATES:
                raise InvalidTransition(f"TERMINAL_IMMUTABLE:{request_id}:{current}")
            if value == current:
                raise InvalidTransition(f"NOT_A_TRANSITION:{current}->{value}")
            if value not in REQUEST_TRANSITIONS.get(current, set()):
                raise InvalidTransition(f"ILLEGAL_TRANSITION:{current}->{value}")
            if value == "completed":
                unresolved = [eid for eid, eff in rec["effects"].items()
                              if eff["outcome"] not in RESOLVED_OUTCOMES]
                if unresolved:
                    raise InvalidTransition(
                        f"UNRESOLVED_EFFECTS:{request_id}:{sorted(unresolved)}")
            rec["state"] = value
            rec[f"{value}_at"] = self.clock.time()
            reqs[request_id] = rec
            state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    # -- effects -----------------------------------------------------------
    def _assert_mutation_allowed(self, state: dict[str, Any]) -> None:
        if state["channel_state"] != ACTIVE:
            raise MutationForbidden(f"CHANNEL_STATE:{state['channel_state']}")   # I5, I7

    def _assert_in_scope(self, rec: dict[str, Any], kind: str,
                         target: dict[str, Any],
                         preconditions: dict[str, Any] | None = None) -> None:
        """I9/I16: enforced at intent, at the marker and at dispatch -- not once at admission.

        The approved SHA is ENFORCED here rather than merely stored: an operation that must
        be pinned to a state has to declare that precondition, and the precondition has to be
        the state this session was approved for.
        """
        auth = rec.get("authorization") or {}
        if not auth:
            raise OutOfScope("NO_AUTHORIZATION_BOUND")
        if kind not in auth["allowed_operations"]:
            raise OutOfScope(
                f"OPERATION_NOT_PERMITTED:{auth['type']}:{kind} "
                f"allowed={auth['allowed_operations']}")
        if not any(all(target.get(k) == v for k, v in allowed.items())
                   for allowed in auth["allowed_targets"]):
            raise OutOfScope(f"TARGET_NOT_PERMITTED:{target}")
        pre = dict(preconditions or {})
        approved_sha = auth.get("expected_main_sha")
        if kind in SHA_BOUND_OPERATIONS:
            if not pre.get("head_sha"):
                raise StaleApprovalSha(
                    f"PRECONDITION_ABSENT:{kind} must pin the state it was approved against")
        if pre.get("head_sha") is not None and pre["head_sha"] != approved_sha:
            raise StaleApprovalSha(
                f"PRECONDITION_SHA_MISMATCH:{pre['head_sha']}!={approved_sha}")
        if (self.expected_main_sha is not None
                and approved_sha is not None
                and approved_sha != self.expected_main_sha):
            raise StaleApprovalSha(
                f"AUTHORIZATION_SHA_STALE:{approved_sha}!={self.expected_main_sha}")

    def _assert_request_live(self, rec: dict[str, Any], request_id: str) -> None:
        """I10: no effect of any kind for a terminal request."""
        if rec["state"] in TERMINAL_REQUEST_STATES:
            raise InvalidTransition(f"REQUEST_TERMINAL:{request_id}:{rec['state']}")

    def _recompute_halt(self, state: dict[str, Any]) -> None:
        """halted_unknown_effect stands while ANY effect is uncertain or conflicting (I7).

        It is cleared only by positive evidence or a provable not-issued/rejected outcome,
        never by elapsed time and never by a negative lookup.  I13: a conflict that has been
        seen is sticky -- ``conflict_seen`` keeps the channel halted even if a later probe
        would have looked clean, until an explicit reconciliation clears it.
        """
        blocking = [eid
                    for rec in state["requests"].values()
                    for eid, eff in rec["effects"].items()
                    if eff["outcome"] in (ISSUED_OR_UNCERTAIN, CONFLICTING)
                    or (eff.get("conflict_seen") and not eff.get("conflict_reconciled"))]
        if blocking:
            state["channel_state"] = HALTED_UNKNOWN_EFFECT
        elif state["channel_state"] == HALTED_UNKNOWN_EFFECT:
            state["channel_state"] = ACTIVE

    def record_intent(self, fence: int, request_id: str, effect_id: str, *,
                      kind: str, target: dict[str, Any],
                      expected_state: dict[str, Any],
                      preconditions: dict[str, Any] | None = None,
                      owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            self._assert_request_live(rec, request_id)
            self._assert_in_scope(rec, kind, target, preconditions)
            keys = dict(rec.get("effect_keys") or {})
            key = canonical_effect_key(kind, target, expected_state, preconditions)
            prior_id = keys.get(key)
            if prior_id is not None and prior_id != effect_id:
                prior = effects.get(prior_id, {})
                # I15: the same logical effect under a different name is still that effect.
                if prior.get("outcome") not in FRESH_EFFECT_ALLOWED_FROM:
                    raise MutationForbidden(
                        f"DUPLICATE_CANONICAL_EFFECT:{effect_id}~{prior_id}:"
                        f"{prior.get('outcome')}")
            if effect_id in effects:
                prior = effects[effect_id]
                if prior["outcome"] not in FRESH_EFFECT_ALLOWED_FROM:
                    raise MutationForbidden(
                        f"EFFECT_NOT_REISSUABLE:{effect_id}:{prior['outcome']}")
                if prior.get("conflict_seen") and not prior.get("conflict_reconciled"):
                    raise ConflictUnresolved(f"CONFLICT_STANDS:{effect_id}")
            attempt = str(uuid.uuid4().hex)            # unique attempt identity per intent
            effects[effect_id] = {
                "kind": kind, "target": dict(target),
                "expected_state": dict(expected_state),
                "preconditions": dict(preconditions or {}),
                "canonical_key": key,
                "attempt_id": attempt,
                "intent_recorded_at": self.clock.time(),
                "issue_attempted": False,
                "outcome": PENDING,
                "probes": [], "artifact": None,
            }
            keys[key] = effect_id
            rec["effects"] = effects; rec["effect_keys"] = keys
            reqs[request_id] = rec; state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    def mark_issue_attempted(self, fence: int, request_id: str, effect_id: str, *,
                             owner_token: str | None = None) -> dict[str, Any]:
        """Written durably INSIDE a fence-checked transaction BEFORE the call is entered.

        A stale owner cannot write this, so by construction it must abort before calling.
        This is what makes NOT_ISSUED_PROVEN provable from the record.  Candidate 002 also
        re-checks scope and request liveness here, so a narrowing that happened after the
        intent cannot be outrun.
        """
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            self._assert_request_live(rec, request_id)
            eff = dict(effects[effect_id])
            self._assert_in_scope(rec, eff["kind"], eff["target"], eff.get("preconditions"))
            if eff["outcome"] not in (PENDING,):
                raise AttemptMismatch(
                    f"NOT_MARKABLE:{effect_id}:{eff['outcome']}")
            if (rec.get("effect_keys") or {}).get(eff["canonical_key"]) != effect_id:
                raise AttemptMismatch(f"NOT_CANONICAL_OWNER:{effect_id}")
            eff["issue_attempted"] = True
            eff["issue_attempted_at"] = self.clock.time()
            eff["marked_attempt_id"] = eff["attempt_id"]      # I21: the attempt we committed
            eff["outcome"] = ISSUED_OR_UNCERTAIN          # uncertain the moment we may call
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec
            state["requests"] = reqs
            state["channel_state"] = HALTED_UNKNOWN_EFFECT   # I7 until resolved
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    def record_probe(self, fence: int, request_id: str, effect_id: str,
                     result: dict[str, Any], *,
                     owner_token: str | None = None) -> dict[str, Any]:
        """Record a probe.  A negative probe NEVER changes the outcome (I6).

        I12: confirmation needs COMPLETE evidence that actually belongs to this effect --
        the probe's own marker, and an artifact whose marker, operation and target all match
        the effect and whose source is recorded.  Partial listings, foreign artifacts and
        near-misses leave the effect uncertain or make it conflicting; they never confirm.
        """
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            eff["probes"] = list(eff["probes"]) + [dict(result)]
            expected_marker = eff["expected_state"].get("marker",
                                                        eff["target"].get("marker"))
            complete = result.get("complete") is True
            provenance = result.get("source")
            probed_marker = result.get("marker")
            found = result.get("found") or []
            # I17 (R-02): provenance is a RECORD, not a truthy value, and the probe must say
            # which attempt it was looking for.
            provenance_ok = (isinstance(provenance, dict)
                             and bool(provenance.get("source"))
                             and provenance.get("observed_at") is not None)
            attempt_ok = (result.get("attempt_id") is not None
                          and result.get("attempt_id") == eff.get("marked_attempt_id",
                                                                  eff.get("attempt_id")))

            def belongs(artifact: dict[str, Any]) -> bool:
                """Complete attribution only.  A MISSING field is a missing proof: an
                artifact that does not state its operation and every target key is not
                evidence about this effect, rather than evidence by default."""
                if expected_marker is not None and artifact.get("marker") != expected_marker:
                    return False
                if artifact.get("kind") != eff["kind"]:
                    return False
                for key, value in eff["target"].items():
                    if artifact.get(key) != value:
                        return False
                for key, value in (eff.get("preconditions") or {}).items():
                    if artifact.get(key) != value:
                        return False
                return True

            mine = [a for a in found if belongs(a)]
            foreign = [a for a in found if not belongs(a)]
            eff["last_probe_assessment"] = {
                "complete": complete, "provenance_ok": provenance_ok,
                "attempt_ok": attempt_ok,
                "marker_matched": probed_marker == expected_marker if expected_marker else None,
                "matching": len(mine), "foreign": len(foreign),
            }
            if not complete or not provenance_ok or not attempt_ok or (
                    expected_marker is not None and probed_marker != expected_marker):
                # incomplete, unattributed or asking the wrong question: not evidence at all
                eff["outcome"] = eff["outcome"]        # deliberately unchanged
                effects[effect_id] = eff
                rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
                self._recompute_halt(state)
                return state
            if len(mine) > 1:
                eff["outcome"] = CONFLICTING
                eff["conflict_seen"] = True
            elif len(mine) == 1:
                artifact = mine[0]
                if artifact.get("state") == eff["expected_state"].get("state"):
                    if eff.get("conflict_seen") and not eff.get("conflict_reconciled"):
                        eff["outcome"] = CONFLICTING      # I13: sticky, never auto-cleared
                    else:
                        eff["outcome"] = CONFIRMED
                        eff["artifact"] = artifact.get("id")
                        eff["confirmed_by"] = {"source": provenance,
                                               "at": self.clock.time()}
                else:
                    eff["outcome"] = CONFLICTING
                    eff["conflict_seen"] = True
            # negative: deliberately unchanged
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

    def reconcile_conflict(self, fence: int, request_id: str, effect_id: str, *,
                           reconciliation: dict[str, Any],
                           owner_token: str | None = None) -> dict[str, Any]:
        """I13: the ONLY way a conflict stops blocking, and it is a human decision.

        The record keeps who decided, on what evidence, and which artifact is authoritative.
        Nothing here contacts any service; the decision is supplied from outside.
        """
        def mutate(state):
            for field in ("decided_by", "decision", "evidence", "authoritative_artifact"):
                if not reconciliation.get(field):
                    raise ConflictUnresolved(f"RECONCILIATION_INCOMPLETE:{field}")
            # I17: a reconciliation may not accept incomplete evidence either.  It has to
            # name the probe it relies on and the artifacts it is deciding between.
            ev = reconciliation["evidence"]
            if not isinstance(ev, dict):
                raise ConflictUnresolved("RECONCILIATION_EVIDENCE_NOT_A_RECORD")
            for field in ("probe_ref", "artifacts_considered", "observed_at"):
                if not ev.get(field):
                    raise ConflictUnresolved(f"RECONCILIATION_EVIDENCE_INCOMPLETE:{field}")
            if reconciliation["decision"] not in ("accept_artifact", "treat_as_failed"):
                raise ConflictUnresolved(
                    f"RECONCILIATION_REFUSED:{reconciliation['decision']}")
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            if not eff.get("conflict_seen"):
                raise ConflictUnresolved(f"NO_CONFLICT_TO_RECONCILE:{effect_id}")
            eff["conflict_reconciled"] = {
                "decided_by": reconciliation["decided_by"],
                "decision": reconciliation["decision"],
                "evidence": reconciliation["evidence"],
                "authoritative_artifact": reconciliation["authoritative_artifact"],
                "at": self.clock.time(),
            }
            eff["outcome"] = (CONFIRMED if reconciliation["decision"] == "accept_artifact"
                              else DEFINITIVELY_REJECTED)
            eff["artifact"] = reconciliation["authoritative_artifact"]
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

    def record_not_issued(self, fence: int, request_id: str, effect_id: str, *,
                          owner_token: str | None = None) -> dict[str, Any]:
        """Only legal when the record shows intent WITHOUT issue_attempted."""
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            if eff.get("issue_attempted"):
                raise MutationForbidden(f"CANNOT_PROVE_NOT_ISSUED:{effect_id}")
            eff["outcome"] = NOT_ISSUED_PROVEN
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

    def record_definitive_rejection(self, fence: int, request_id: str, effect_id: str,
                                    *, contract: str,
                                    owner_token: str | None = None) -> dict[str, Any]:
        """A terminal downstream rejection whose contract excludes deferred completion."""
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            eff["outcome"] = DEFINITIVELY_REJECTED
            eff["rejection_contract"] = contract
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

    # -- channel state -----------------------------------------------------
    def halt(self, fence: int, reason: str) -> dict[str, Any]:
        """Halting REDUCES authority, so it is fence-checked but deliberately does not
        require a live lease or the owner token: an owner whose lease lapsed must still be
        able to fail closed, and that is the narrowly defined authority-reducing exception
        (R-05).  If the halt itself cannot be persisted the store's gate stays armed, now
        including a failure before the first replace (R-03)."""
        def mutate(state):
            state["channel_state"] = HALTED
            state["halt_reason"] = reason
            state["halted_at"] = self.clock.time()
            return state
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            if int(state["owner"]["fence"]) != int(fence):
                raise FenceStale(
                    f"FENCE_STALE:writer={fence} stored={state['owner']['fence']}")
            new = mutate(dict(state))
            return self.doc.commit(new, previous=state, safety_transition=True)

    def begin_quiesce(self, fence: int, *, owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            state["channel_state"] = QUIESCING
            return state
        return self._txn(mutate, fence=fence, require_active=True, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    def freeze(self, fence: int, *, owner_token: str | None = None) -> dict[str, Any]:
        """Quiescence is a STATE, not a glance: every request terminal and no uncertain effect."""
        def mutate(state):
            if state["channel_state"] != QUIESCING:
                raise NotActive(f"NOT_QUIESCING:{state['channel_state']}")
            for rid, rec in state["requests"].items():
                if rec["state"] not in TERMINAL_REQUEST_STATES:
                    raise NotActive(f"NON_TERMINAL_REQUEST:{rid}")
                for eid, eff in rec["effects"].items():
                    if eff["outcome"] in (ISSUED_OR_UNCERTAIN, CONFLICTING, PENDING):
                        raise NotActive(f"UNRESOLVED_EFFECT:{eid}:{eff['outcome']}")
                    if eff.get("conflict_seen") and not eff.get("conflict_reconciled"):
                        raise NotActive(f"UNRECONCILED_CONFLICT:{eid}")
            state["channel_state"] = FROZEN
            state["frozen_at"] = self.clock.time()
            state["frozen_digest"] = digest_of(state["requests"])
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)
