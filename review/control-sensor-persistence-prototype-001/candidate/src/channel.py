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


class DispatchRefused(MutationForbidden):
    """I22 (R-06): the committed ledger does not authorise this dispatch.  No call was made."""


class EvidenceRejected(MutationForbidden):
    """I23 (R-02): the result is not independently observed evidence about this attempt."""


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

# R-01: the canonical authorization fields.  The binding IS this projection -- nothing more,
# nothing defaulted -- and the channel recomputes its digest from the record the verifier
# returns, so a caller-supplied digest is never trusted.
GRANT_FIELDS = ("request_id", "source_review_id", "predecessor_event_key", "type",
                "repo", "control_pr", "work_pr", "allowed_operations", "allowed_targets",
                "preconditions", "risk_class", "approval_baseline_sha", "target_head_sha",
                "stop_after_report", "expires_at", "nonce")
# Fields that may legitimately be absent: a report-only approval pins no target head.
GRANT_OPTIONAL = ("target_head_sha",)
# Capabilities whose EMPTY value is a distinct refusal from a missing one.
GRANT_CAPABILITIES = ("allowed_operations", "allowed_targets")

# Operations whose effect MUST pin the state it was approved against.  A merge approved for
# one head is not approved for another, so the precondition is mandatory, not decorative.
SHA_BOUND_OPERATIONS = {"merge", "pr_merge"}

# R-01/R-06: the normalized target schema.  A target is matched by EXACT normalized equality,
# never by permissive partial matching, so neither a missing key nor a decorative extra one
# can select an authorization entry it does not equal.
TARGET_SCHEMA = {
    "report_comment": ("pr",),
    "merge": ("pr",),
    "pr_merge": ("pr",),
    "push_branch": ("branch",),
    "open_pr": ("base",),
}
# Which precondition keys each operation may carry, and which it must.
PRECONDITION_REQUIRED = {"merge": ("head_sha",), "pr_merge": ("head_sha",)}
PRECONDITION_ALLOWED = {"merge": ("head_sha",), "pr_merge": ("head_sha",)}

_VERIFIER_SEALED = False


def normalize_target(kind: str, target: dict[str, Any]) -> dict[str, Any]:
    """Project a target onto exactly the keys its operation declares."""
    schema = TARGET_SCHEMA.get(kind)
    if schema is None:
        raise OutOfScope(f"TARGET_SCHEMA_UNKNOWN_OPERATION:{kind}")
    if not isinstance(target, dict):
        raise OutOfScope(f"TARGET_NOT_A_RECORD:{target!r}")
    missing = [k for k in schema if target.get(k) is None]
    if missing:
        raise OutOfScope(f"TARGET_FIELD_MISSING:{kind}:{missing}")
    extra = [k for k in target if k not in schema]
    if extra:
        raise OutOfScope(f"TARGET_FIELD_UNKNOWN:{kind}:{sorted(extra)}")
    return {k: target[k] for k in schema}


def normalize_preconditions(kind: str, preconditions: dict[str, Any] | None
                            ) -> dict[str, Any]:
    pre = dict(preconditions or {})
    allowed = set(PRECONDITION_ALLOWED.get(kind, ()))
    unknown = sorted(k for k in pre if k not in allowed)
    if unknown:
        raise OutOfScope(f"PRECONDITION_FIELD_UNKNOWN:{kind}:{unknown}")
    for name in PRECONDITION_REQUIRED.get(kind, ()):
        if not pre.get(name):
            raise StaleApprovalSha(
                f"PRECONDITION_ABSENT:{kind} must pin {name}")
    return pre


def register_approval_verifier(verifier) -> None:
    """Installed by the authority module at import time, exactly once.

    Fail closed by construction: with no verifier installed, nothing can be admitted, so a
    tree that forgets to load its authority module cannot accidentally run unauthorised.

    R-01: the registration is SEALED after the first call.  A replaceable verifier is
    equivalent to no verifier at all, because a later caller could install one that vouches
    for everything.
    """
    global _APPROVAL_VERIFIER, _VERIFIER_SEALED
    if _VERIFIER_SEALED:
        raise NoApproval(
            "VERIFIER_ALREADY_SEALED:the approval verifier cannot be replaced")
    _APPROVAL_VERIFIER = verifier
    _VERIFIER_SEALED = True


@dataclass(frozen=True)
class Grant:
    """The admission token.  Only ``mint_grant`` can build one (I16)."""

    binding: dict[str, Any]
    _mint: Any = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self._mint is not _GRANT_MINT:
            raise NoApproval("GRANT_NOT_MINTED:a scope dictionary does not approve anything")


# R-02: a complete listing is one whose cursor terminated.  A bare ``complete: true`` is an
# adapter's self-assertion and proves nothing.
OBSERVATION_TERMINAL_CURSOR = "END"

OBSERVATION_FIELDS = ("observer_id", "marker", "found", "complete", "cursor", "observed_at")

# R-02: adapter contracts this ledger recognises as excluding deferred completion.  An
# unrecognised contract string decides nothing.
RECOGNISED_REJECTION_CONTRACTS = {"no_deferred_completion"}


def attestation_for(observation: dict[str, Any], secret: str) -> str:
    """Recompute an observation's attestation.

    FIXTURE ONLY.  This models the behaviour an authenticated observation channel would have
    to exhibit -- content that a dishonest adapter cannot attest to -- and it is emphatically
    not a cryptographic signature, a key, or any host-level guarantee.
    """
    body = {name: observation.get(name) for name in OBSERVATION_FIELDS}
    body["secret"] = secret
    return digest_of(body)


def canonical_binding(record: dict[str, Any]) -> dict[str, Any]:
    """The normalized projection the digest is taken over, computed the same way on both
    sides so the channel never has to trust the minting side's arithmetic."""
    canon: dict[str, Any] = {}
    for name in GRANT_FIELDS:
        value = record.get(name)
        if name in ("source_review_id", "control_pr", "work_pr"):
            canon[name] = int(value) if value is not None else None
        elif name == "allowed_operations":
            canon[name] = sorted(str(v) for v in (value or []))
        elif name == "allowed_targets":
            canon[name] = sorted((dict(t) for t in (value or [])), key=digest_of)
        elif name == "preconditions":
            canon[name] = dict(value or {})
        else:
            canon[name] = value
    return canon


def mint_grant(approval: Any, binding: dict[str, Any]) -> Grant:
    """Mint an admission grant from an approval the registered verifier vouches for.

    ``approval`` is whatever the authority module validated (its own mint-guarded
    ``Authorization``).  This module never inspects review prose and never decides authority
    itself.

    R-01/G-1: the verifier returns the approval's CANONICAL RECORD, and this function
    recomputes the digest from that record and requires the binding to equal it field by
    field.  A caller can therefore no longer present a legitimately minted approval next to a
    binding that names a different target or operation, and ``approval_digest`` is no longer
    a value the minting side gets to choose.
    """
    if _APPROVAL_VERIFIER is None:
        raise NoApproval("NO_APPROVAL_VERIFIER_REGISTERED")
    record = _APPROVAL_VERIFIER(approval)
    if not record:
        raise NoApproval(f"APPROVAL_NOT_VOUCHED:{type(approval).__name__}")
    for field_name in GRANT_FIELDS:
        if field_name not in binding:
            raise NoApproval(f"BINDING_INCOMPLETE:{field_name}")
        value = binding[field_name]
        if value is None:
            if field_name in GRANT_OPTIONAL:
                continue
            raise NoApproval(f"BINDING_INCOMPLETE:{field_name}")
        if isinstance(value, (list, dict, str)) and len(value) == 0:
            if field_name in GRANT_CAPABILITIES:
                raise NoApproval(
                    f"BINDING_EMPTY_CAPABILITY:{field_name}:an empty capability cannot act")
            if field_name == "preconditions":
                continue
            raise NoApproval(f"BINDING_EMPTY:{field_name}")
    if binding["stop_after_report"] is not True:
        raise NoApproval("BINDING_STOP_ABSENT")
    canon_record = canonical_binding(record)
    canon_binding = canonical_binding(binding)
    if binding.get("approval_digest") != digest_of(canon_record):
        raise NoApproval("APPROVAL_DIGEST_MISMATCH:the digest is not the approval's own")
    for name in GRANT_FIELDS:
        if canon_binding[name] != canon_record[name]:
            raise NoApproval(f"BINDING_NOT_CANONICAL:{name}")
    return Grant(binding=dict(canon_binding, approval_digest=binding["approval_digest"]),
                 _mint=_GRANT_MINT)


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
        # R-01: fixture revocation list, keyed by approval nonce.  A real deployment would
        # resolve this from the authoritative record store; here it is injected.
        self.revoked_nonces: set[str] = set()
        # IR-001: the INDEPENDENTLY INJECTED trusted record source.  Candidate 004 verified a
        # grant only against itself -- it recomputed the digest from the binding the caller
        # held -- so a caller that mutated the binding AND recomputed the digest passed every
        # check.  Admission now resolves the authoritative record for the request id from
        # here and compares field by field, so the caller's copy is never the authority.
        self.record_source: Any = None
        # R-02: observers this channel independently trusts.  The SUBMIT adapter is never
        # one of them: an adapter may be trusted to be deterministic, never to be honest.
        self.trusted_observers: dict[str, Any] = {}

    def register_record_source(self, source: Any) -> None:
        """Install the trusted record source (IR-001).

        ``source(request_id)`` returns the canonical authorization record the approver holds,
        or ``None``.  It is a FIXTURE: no credential, key or service is involved, and this
        models only the behaviour an authoritative record store would have to exhibit.
        """
        self.record_source = source

    def trust_observer(self, observer_id: str, secret: str) -> None:
        """Register an independently trusted observation source (fixture).

        The "secret" is a fixture token used to recompute an attestation.  It is not a key,
        nothing signs anything, and this models only the BEHAVIOUR an authenticated observer
        would have to exhibit.
        """
        self.trusted_observers[str(observer_id)] = secret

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
            if state["channel_state"] == FROZEN:
                # R-05: frozen is TERMINAL.  There is no transition out of it, so a takeover
                # of a frozen channel grants a fence and no capability whatsoever.
                raise NotActive("CHANNEL_FROZEN:terminal, no transition out")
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
                if field not in reconciliation:
                    raise StoreError(f"RECONCILIATION_INCOMPLETE:{field}")
                if not reconciliation[field]:
                    # R-04: an EXPLICITLY EMPTY history is meaningful only when the
                    # watermark agrees that the store held nothing.  Missing is still a
                    # refusal, and an empty claim against a non-empty watermark is caught by
                    # the completeness check below.
                    if not (field == "reconciled_requests"
                            and isinstance(reconciliation[field], (list, tuple))):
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
            seen_requests: dict[str, str] = {}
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
                rid = str(record["request_id"])
                if key in seen_reviews and seen_reviews[key] != rid:
                    raise StoreError(
                        f"RECONCILIATION_IDENTITY_CONFLICT:{key} claimed by "
                        f"{seen_reviews[key]} and {rid}")
                # R-04: the OTHER direction, which candidate 003 never checked.  One request
                # id under two source reviews would otherwise be collapsed silently by the
                # rebuild, leaving an index whose two directions disagree.
                if rid in seen_requests and seen_requests[rid] != key:
                    raise StoreError(
                        f"RECONCILIATION_REQUEST_CONFLICT:{rid} claims reviews "
                        f"{seen_requests[rid]} and {key}")
                seen_reviews[key] = rid
                seen_requests[rid] = key
            if reconciliation["decision"] != "accept_state_loss":
                raise StoreError(f"RECONCILIATION_REFUSED:{reconciliation['decision']}")
            declared = identity.get("channel") or {}
            if declared and (declared.get("repo") != repo or int(declared.get("pr", -1)) != pr):
                raise StoreError(f"IDENTITY_CHANNEL_MISMATCH:{declared}")
            if self.doc.current.exists():
                raise ChannelError("STATE_PRESENT_NOT_A_LOSS")
            # R-04: consistency is not completeness.  The watermark records how many
            # requests the store held and a digest over every request AND effect it had,
            # unresolved ones included, so a reconciliation that omits or substitutes
            # history -- or quietly drops an unresolved effect so a terminal-only account
            # looks complete -- is refused instead of being believed.
            reconstructed = {
                str(r["request_id"]): {
                    "source_review_id": int(r["source_review_id"]),
                    "state": r["final_state"],
                    "effects": dict(r.get("effects") or {}),
                } for r in records}
            completeness_verified = False
            if "request_count" in identity and "history_digest" in identity:
                if len(reconstructed) != int(identity["request_count"]):
                    raise StoreError(
                        f"RECONCILIATION_HISTORY_INCOMPLETE:count "
                        f"{len(reconstructed)}!={identity['request_count']}")
                rebuilt = type(self.doc).history_digest_of(reconstructed)
                if rebuilt != identity["history_digest"]:
                    raise StoreError(
                        "RECONCILIATION_HISTORY_INCOMPLETE:history digest does not match the "
                        "watermark; a request or effect is missing or substituted")
                completeness_verified = True
            payload = _empty(repo, pr)
            payload["boot_at"] = self.boot_at
            payload["owner"] = dict(payload["owner"])
            # R-04: a store rebuilt from an operator's assertion is NOT activatable.  It
            # comes back halted and barred, so no capability is granted, nothing can be
            # admitted, and no uncertainty is erased by the reconstruction.
            payload["channel_state"] = HALTED
            payload["halt_reason"] = "recovered_from_state_loss"
            payload["activation_barred"] = True
            payload["completeness_verified"] = completeness_verified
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
                    "claimed_at": self.clock.time(),
                    "effects": dict(r.get("effects") or {}), "effect_keys": {},
                    "authorization": {},
                    "provenance": "operator_asserted_unverified",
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
        """IR-004: a lease is live only on an UNAMBIGUOUS time observation.

        Candidate 004 refused a large rollback only because the result still looked expired.
        A SMALL rollback -- now slightly earlier than the last renewal -- produced a negative
        elapsed time and therefore looked live, so an invalid clock reading could extend
        authority at exactly the boundary that matters.  Any observation at or before the
        recorded renewal is now treated as ambiguous and fails closed.
        """
        owner = state["owner"]
        if not owner["owner_id"]:
            return False
        if owner["renewed_at"] < self.boot_at:
            return False            # predates boot: lapsed-but-unproven, never "alive"
        now = self.clock.time()
        if now < owner["renewed_at"]:
            return False            # the clock went backwards: ambiguous, never "alive"
        return (now - owner["renewed_at"]) < owner["lease_seconds"]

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
                         require_live_lease=True, require_owner_auth=True)

    # -- requests ----------------------------------------------------------
    def _authorization_block(self, state: dict[str, Any], request_id: str, review_id: int,
                             binding: dict[str, Any]) -> dict[str, Any]:
        """I9/I16: the immutable authorization every later effect is checked against.

        It is copied from the VERIFIED GRANT, not from a caller-supplied scope, so the
        ledger cannot carry a capability nobody approved.
        """
        channel = state["channel"]
        auth = {name: binding[name] for name in GRANT_FIELDS}
        auth["channel"] = {"repo": channel["repo"], "pr": int(channel["pr"])}
        auth["approval_digest"] = binding["approval_digest"]
        # Normalized per operation, here, so every later boundary compares like with like.
        auth["allowed_targets"] = [dict(t) for t in binding["allowed_targets"]]
        by_op: dict[str, list[dict[str, Any]]] = {}
        for op in sorted(binding["allowed_operations"]):
            entries = []
            for t in binding["allowed_targets"]:
                try:
                    entries.append(normalize_target(op, t))
                except OutOfScope:
                    continue          # a pr-shaped target is simply not a branch-shaped one
            by_op[op] = entries
        auth["allowed_targets_by_operation"] = by_op
        return auth

    def _check_grant(self, state: dict[str, Any], grant: Any, request_id: str,
                     review_id: int) -> dict[str, Any]:
        """I16: the grant is the authority, and it must bind to exactly this admission."""
        if not isinstance(grant, Grant):
            raise NoApproval(
                f"NOT_A_GRANT:{type(grant).__name__}:admission needs a minted approval")
        b = grant.binding
        # R-01: re-verify the binding at ADMISSION too.  A Grant is frozen but its binding is
        # a dict, so a caller that mutates it after minting would otherwise reach the ledger
        # with a capability the approval never carried.
        if digest_of(canonical_binding(b)) != b.get("approval_digest"):
            raise NoApproval("BINDING_MUTATED_AFTER_MINT")
        if str(b["request_id"]) != str(request_id):
            raise NoApproval(f"GRANT_REQUEST_MISMATCH:{b['request_id']}!={request_id}")
        if int(b["source_review_id"]) != int(review_id):
            raise NoApproval(
                f"GRANT_REVIEW_MISMATCH:{b['source_review_id']}!={review_id}")
        chan = state["channel"]
        # IR-001: self-consistency is not authority.  A caller that edits the binding AND
        # recomputes its digest is still self-consistent, so the authoritative record is
        # resolved INDEPENDENTLY and the binding must equal it field by field.
        if self.record_source is None:
            raise NoApproval(
                "NO_TRUSTED_RECORD_SOURCE:admission cannot verify a grant against anything")
        authoritative = self.record_source(str(request_id))
        if not authoritative:
            raise NoApproval(f"NO_AUTHORITATIVE_RECORD:{request_id}")
        canon_authoritative = canonical_binding(authoritative)
        canon_presented = canonical_binding(b)
        for name in GRANT_FIELDS:
            if canon_presented[name] != canon_authoritative[name]:
                raise NoApproval(
                    f"BINDING_NOT_THE_AUTHORITATIVE_RECORD:{name}")
        if b.get("approval_digest") != digest_of(canon_authoritative):
            raise NoApproval("APPROVAL_DIGEST_NOT_THE_RECORD")
        if b["type"] not in TYPE_OPERATIONS:
            raise NoApproval(f"GRANT_UNKNOWN_TYPE:{b['type']!r}")
        if not set(b["allowed_operations"]) <= set(TYPE_OPERATIONS[b["type"]]):
            raise OutOfScope(
                "GRANT_WIDER_THAN_TYPE:"
                f"{sorted(set(b['allowed_operations']) - set(TYPE_OPERATIONS[b['type']]))}")
        if b["repo"] != chan["repo"] or int(b["control_pr"]) != int(chan["pr"]):
            raise NoApproval(
                f"GRANT_CONTROL_CHANNEL_MISMATCH:{b['repo']}#{b['control_pr']}")
        if not b["predecessor_event_key"]:
            raise NoApproval("GRANT_PREDECESSOR_ABSENT")
        if b["risk_class"] not in ("LOW", "MEDIUM", "HIGH", "CRITICAL"):
            raise NoApproval(f"GRANT_RISK_CLASS_UNKNOWN:{b['risk_class']!r}")
        # R-01: the approval BASELINE is the state the approval was granted against; the
        # TARGET HEAD is the head a state-changing effect may touch.  They are different
        # facts and are checked separately.
        if (self.expected_main_sha is not None
                and b["approval_baseline_sha"] != self.expected_main_sha):
            raise StaleApprovalSha(
                f"APPROVAL_BASELINE_DRIFT:{b['approval_baseline_sha']}!="
                f"{self.expected_main_sha}")
        if set(b["allowed_operations"]) & SHA_BOUND_OPERATIONS and not b.get("target_head_sha"):
            raise StaleApprovalSha(
                "GRANT_TARGET_HEAD_ABSENT:a state-changing operation must name its head")
        # Every declared target must be usable by at least one declared operation.  A target
        # is operation-shaped, so a pr-shaped target is simply not a branch-shaped one; what
        # is forbidden is a target no approved operation could ever act on.
        for target in b["allowed_targets"]:
            usable = False
            for op in b["allowed_operations"]:
                try:
                    normalize_target(op, target)
                except OutOfScope:
                    continue
                usable = True
            if not usable:
                raise OutOfScope(
                    f"GRANT_TARGET_UNUSABLE:{target} fits no approved operation")
        if str(b["nonce"]) in self.revoked_nonces:
            raise NoApproval(f"APPROVAL_REVOKED:{b['nonce']}")
        if float(b["expires_at"]) <= float(self.clock.time()):
            raise NoApproval(
                f"APPROVAL_EXPIRED:{b['expires_at']}<={self.clock.time()}")
        used = (state.get("used_nonces") or {})
        bound_to = used.get(str(b["nonce"]))
        if bound_to is not None and bound_to != str(request_id):
            raise NoApproval(
                f"APPROVAL_REPLAYED:{b['nonce']} already admitted {bound_to}")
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
            used = dict(state.get("used_nonces") or {})
            used[str(binding["nonce"])] = str(request_id)     # R-01: one-use
            state["requests"] = reqs
            state["review_index"] = index
            state["used_nonces"] = used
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
        # R-01/R-06: EXACT normalized equality, never permissive partial matching.
        wanted = normalize_target(kind, target)
        by_op = auth.get("allowed_targets_by_operation")
        if by_op is not None:
            permitted = by_op.get(kind) or []
        else:
            permitted = []
            for t in auth["allowed_targets"]:
                try:
                    permitted.append(normalize_target(kind, t))
                except OutOfScope:
                    continue
        if wanted not in permitted:
            raise OutOfScope(f"TARGET_NOT_PERMITTED:{wanted}")
        pre = normalize_preconditions(kind, preconditions)
        # IR-001: preconditions the approval DECLARED are enforced, not merely carried.
        approved_pre = auth.get("preconditions") or {}
        for key, value in approved_pre.items():
            if pre.get(key) != value:
                raise OutOfScope(
                    f"PRECONDITION_NOT_AS_APPROVED:{key}:{pre.get(key)!r}!={value!r}")
        baseline = auth.get("approval_baseline_sha")
        target_head = auth.get("target_head_sha")
        if pre.get("head_sha") is not None and pre["head_sha"] != target_head:
            raise StaleApprovalSha(
                f"TARGET_HEAD_MISMATCH:{pre['head_sha']}!={target_head}")
        if (self.expected_main_sha is not None
                and baseline is not None
                and baseline != self.expected_main_sha):
            raise StaleApprovalSha(
                f"APPROVAL_BASELINE_DRIFT:{baseline}!={self.expected_main_sha}")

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
        # IR-005: an EXPLICIT stop is latched and lives in its own field.  Candidate 004
        # recomputed ``channel_state`` from effect outcomes alone, so an explicit halt raised
        # while an effect was outstanding was overwritten by halted_unknown_effect and then
        # promoted back to active once that effect resolved -- an independent STOP erased by
        # attempt-induced uncertainty.  The latch is never cleared here.
        latched = bool(state.get("halt_latched")) or bool(state.get("activation_barred"))
        if latched:
            if state["channel_state"] not in (HALTED, FROZEN):
                state["channel_state"] = HALTED
            return
        if blocking:
            state["channel_state"] = HALTED_UNKNOWN_EFFECT
        elif state["channel_state"] == HALTED_UNKNOWN_EFFECT:
            state["channel_state"] = ACTIVE

    def _check_reissue(self, state: dict[str, Any], request_id: str, effect_id: str,
                       key: str, prior: dict[str, Any],
                       reissue: dict[str, Any] | None) -> dict[str, Any]:
        """IR-006: a terminal FAILURE does not authorise another attempt.

        Candidate 004 let any effect whose outcome was ``not_issued_proven`` or
        ``definitively_rejected`` be re-intended under the ORIGINAL grant: the previous
        failure was itself the permission.  A fresh attempt now needs its own authorization,
        resolved from the trusted record source, naming this exact request, this canonical
        effect identity and the attempt ordinal it authorises, with an unused nonce.
        """
        if self.record_source is None:
            raise NoApproval("NO_TRUSTED_RECORD_SOURCE:a reissue cannot be authorised")
        if not reissue:
            raise NoApproval(
                f"REISSUE_NOT_AUTHORISED:{effect_id}:a terminal failure is not permission")
        authoritative = self.record_source(
            f"{request_id}#reissue:{len(prior.get('attempt_history') or []) + 1}")
        if not authoritative:
            raise NoApproval(f"NO_AUTHORITATIVE_REISSUE_RECORD:{effect_id}")
        for field_name in ("request_id", "canonical_key", "attempt_ordinal", "nonce",
                           "expires_at"):
            if authoritative.get(field_name) in (None, "", [], {}):
                raise NoApproval(f"REISSUE_RECORD_INCOMPLETE:{field_name}")
            if reissue.get(field_name) != authoritative.get(field_name):
                raise NoApproval(f"REISSUE_NOT_THE_AUTHORITATIVE_RECORD:{field_name}")
        if str(authoritative["request_id"]) != str(request_id):
            raise NoApproval(
                f"REISSUE_REQUEST_MISMATCH:{authoritative['request_id']}!={request_id}")
        if authoritative["canonical_key"] != key:
            raise NoApproval("REISSUE_EFFECT_MISMATCH:this is not that logical effect")
        expected_ordinal = len(prior.get("attempt_history") or []) + 1
        if int(authoritative["attempt_ordinal"]) != expected_ordinal:
            raise NoApproval(
                f"REISSUE_ORDINAL_MISMATCH:{authoritative['attempt_ordinal']}!="
                f"{expected_ordinal}")
        if float(authoritative["expires_at"]) <= float(self.clock.time()):
            raise NoApproval(f"REISSUE_EXPIRED:{authoritative['expires_at']}")
        if str(authoritative["nonce"]) in self.revoked_nonces:
            raise NoApproval(f"REISSUE_REVOKED:{authoritative['nonce']}")
        used = state.get("used_nonces") or {}
        if str(authoritative["nonce"]) in used:
            raise NoApproval(f"REISSUE_REPLAYED:{authoritative['nonce']}")
        return dict(authoritative)

    def record_intent(self, fence: int, request_id: str, effect_id: str, *,
                      kind: str, target: dict[str, Any],
                      expected_state: dict[str, Any],
                      preconditions: dict[str, Any] | None = None,
                      reissue: dict[str, Any] | None = None,
                      owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            self._assert_request_live(rec, request_id)
            self._assert_in_scope(rec, kind, target, preconditions)
            keys = dict(rec.get("effect_keys") or {})
            key = canonical_effect_key(kind, target, expected_state, preconditions)
            reissue_record = None
            history: list[dict[str, Any]] = []
            prior_id = keys.get(key)
            if prior_id is not None and prior_id != effect_id:
                prior = effects.get(prior_id, {})
                # I15: the same logical effect under a different name is still that effect.
                if prior.get("outcome") not in FRESH_EFFECT_ALLOWED_FROM:
                    raise MutationForbidden(
                        f"DUPLICATE_CANONICAL_EFFECT:{effect_id}~{prior_id}:"
                        f"{prior.get('outcome')}")
                reissue_record = self._check_reissue(state, request_id, effect_id, key,
                                                     prior, reissue)
            if effect_id in effects:
                prior = effects[effect_id]
                if prior["outcome"] not in FRESH_EFFECT_ALLOWED_FROM:
                    raise MutationForbidden(
                        f"EFFECT_NOT_REISSUABLE:{effect_id}:{prior['outcome']}")
                if prior.get("conflict_seen") and not prior.get("conflict_reconciled"):
                    raise ConflictUnresolved(f"CONFLICT_STANDS:{effect_id}")
                if reissue_record is None:
                    reissue_record = self._check_reissue(state, request_id, effect_id, key,
                                                         prior, reissue)
                # IR-006: the previous attempt and its evidence are PRESERVED, never
                # overwritten, so a reissue cannot erase what the earlier one recorded.
                history = list(prior.get("attempt_history") or [])
                history.append({
                    "attempt_id": prior.get("attempt_id"),
                    "marked_attempt_id": prior.get("marked_attempt_id"),
                    "outcome": prior.get("outcome"),
                    "probes": list(prior.get("probes") or []),
                    "artifact": prior.get("artifact"),
                    "dispatch_consumed": bool(prior.get("dispatch_consumed")),
                    "conflict_seen": bool(prior.get("conflict_seen")),
                    "superseded_at": self.clock.time(),
                })
            if reissue_record is not None:
                used = dict(state.get("used_nonces") or {})
                used[str(reissue_record["nonce"])] = f"{request_id}#{effect_id}"
                state["used_nonces"] = used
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
                "attempt_history": history,
                "reissue_authorization": (
                    {"nonce": reissue_record["nonce"],
                     "attempt_ordinal": reissue_record["attempt_ordinal"]}
                    if reissue_record else None),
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

    def consume_dispatch(self, fence: int, request_id: str, effect_id: str, *,
                         attempt_id: str, kind: str, target: dict[str, Any],
                         expected_state: dict[str, Any],
                         preconditions: dict[str, Any] | None = None,
                         owner_token: str | None = None) -> dict[str, Any]:
        """I22 (R-06): the dispatch capability, consumed as ONE conditional durable write.

        Candidate 003 checked the ledger and then called; the check was a pure read, so a
        second caller holding the same attempt passed the same check, and an owner whose
        fence had been superseded after it wrote the marker was not detected at all.  Here
        every condition and the consumption are the SAME locked transaction:

          * the caller is the current owner -- fence, live lease and lease token;
          * the request is live and the operation, target, baseline and target head are
            inside the immutable authorization;
          * this effect is still the canonical owner of its operation identity;
          * the attempt is exactly the attempt the marker committed;
          * the outcome is the uncertainty THIS attempt introduced -- and the channel is
            halted for this effect and no other, so a generic halt or somebody else's
            unresolved effect can never be mistaken for eligibility;
          * no conflict stands, and the marker has not already been consumed.

        On success the consumption stamp is committed BEFORE the caller may call out, so a
        crash between the stamp and the call leaves the effect uncertain and stopped -- never
        redispatchable.  This narrows the window between the last check and the external
        call; it does NOT close it, and nothing here should be read as claiming otherwise.
        """
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs.get(request_id) or {})
            if not rec:
                raise DispatchRefused(f"UNKNOWN_REQUEST:{request_id}")
            self._assert_request_live(rec, request_id)
            self._assert_in_scope(rec, kind, target, preconditions)
            effects = dict(rec["effects"])
            eff = dict(effects.get(effect_id) or {})
            if not eff:
                raise DispatchRefused(f"NO_INTENT_RECORDED:{effect_id}")
            key = canonical_effect_key(kind, target, expected_state, preconditions)
            owner_of_key = (rec.get("effect_keys") or {}).get(key)
            if owner_of_key != effect_id:
                raise DispatchRefused(f"NOT_CANONICAL_OWNER:{effect_id}~{owner_of_key}")
            if eff.get("canonical_key") != key:
                raise DispatchRefused(
                    f"EFFECT_IDENTITY_CHANGED:{eff.get('canonical_key')}!={key}")
            if eff.get("attempt_id") != attempt_id:
                raise DispatchRefused(
                    f"SUPERSEDED_ATTEMPT:{effect_id}:{eff.get('attempt_id')}!={attempt_id}")
            if eff.get("marked_attempt_id") != attempt_id:
                raise DispatchRefused(
                    f"ATTEMPT_NOT_MARKED:{effect_id}:{eff.get('marked_attempt_id')}")
            if eff.get("outcome") != ISSUED_OR_UNCERTAIN:
                raise DispatchRefused(f"NOT_DISPATCHABLE:{effect_id}:{eff.get('outcome')}")
            if eff.get("conflict_seen") and not eff.get("conflict_reconciled"):
                raise DispatchRefused(f"CONFLICT_STANDS:{effect_id}")
            if eff.get("dispatch_consumed"):
                raise DispatchRefused(
                    f"ATTEMPT_ALREADY_DISPATCHED:{effect_id}:{attempt_id}")
            # The ONLY acceptable channel state is the uncertainty this attempt introduced.
            if state["channel_state"] != HALTED_UNKNOWN_EFFECT:
                raise DispatchRefused(f"CHANNEL_STATE:{state['channel_state']}")
            blocking = {eid
                        for r in state["requests"].values()
                        for eid, e in r["effects"].items()
                        if e["outcome"] in (ISSUED_OR_UNCERTAIN, CONFLICTING)
                        or (e.get("conflict_seen") and not e.get("conflict_reconciled"))}
            if blocking != {effect_id}:
                raise DispatchRefused(
                    f"OTHER_UNRESOLVED_EFFECTS:{sorted(blocking - {effect_id})}")
            eff["dispatch_consumed"] = True
            eff["dispatched_at"] = self.clock.time()
            eff["dispatch_fence"] = int(state["owner"]["fence"])
            eff["dispatch_owner"] = state["owner"]["claimant_id"]
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

    def reconcile_recovery(self, *, reconciliation: dict[str, Any],
                           authenticated_by: str | None = None) -> dict[str, Any]:
        """R-03: clear the recovery gate, committing the SAFE state first when required.

        ``accept_and_remain_halted`` durably installs the halted channel state as a new
        generation and only then clears the gate, so a reopened store can never come back
        permissive.  If that commit fails, the gate stays armed and nothing has been
        laundered.  ``verified_outcome`` clears the gate only when the operator's cited
        generation, fence, document digest and observed channel state match the marker.
        """
        with self.doc.section.locked():
            marker = self.doc.validate_recovery(reconciliation,
                                                authenticated_by=authenticated_by)
            if reconciliation["decision"] == "accept_and_remain_halted":
                current = self.doc.read_unverified_current()
                if current is None:
                    raise StoreError("NO_CURRENT_TO_HALT")
                safe = dict(current)
                safe["channel_state"] = HALTED
                safe["halt_reason"] = f"recovery:{reconciliation['decision']}"
                safe["halted_at"] = self.clock.time()
                safe["recovered_by"] = authenticated_by
                safe["halt_latched"] = True                       # IR-005
                self.doc.commit(safe, previous=current, safety_transition=True)
            self.doc.clear_gate(receipt=self.doc._recovery_receipt)
            return marker

    def _verified_citation(self, eff: dict[str, Any], probe_ref: str) -> dict[str, Any]:
        """Find the recorded probe a reconciliation cites and re-verify it (R-02).

        A reconciliation may not decide on a string: it must name a probe this ledger
        actually recorded, that probe must still verify against a trusted observer, and the
        listing must be complete.  Otherwise nothing is resolved.
        """
        for raw in eff.get("probes") or []:
            observation = raw.get("observation")
            if not isinstance(observation, dict):
                continue
            if observation.get("attestation") != probe_ref:
                continue
            secret = self.trusted_observers.get(str(observation.get("observer_id")))
            if secret is None:
                raise ConflictUnresolved(
                    f"CITED_OBSERVER_NOT_TRUSTED:{observation.get('observer_id')!r}")
            if observation.get("attestation") != attestation_for(observation, secret):
                raise ConflictUnresolved("CITED_OBSERVATION_ATTESTATION_INVALID")
            if (observation.get("complete") is not True
                    or observation.get("cursor") != OBSERVATION_TERMINAL_CURSOR):
                raise ConflictUnresolved("CITED_OBSERVATION_INCOMPLETE")
            return observation
        raise ConflictUnresolved(
            "CONFLICT_EVIDENCE_NOT_CITED:no recorded probe of this effect matches probe_ref")

    def _artifacts_of_this_attempt(self, eff: dict[str, Any],
                                   observation: dict[str, Any]) -> list[dict[str, Any]]:
        marked = eff.get("marked_attempt_id")
        expected_marker = eff["expected_state"].get("marker", eff["target"].get("marker"))
        out = []
        for artifact in observation.get("found") or []:
            if expected_marker is not None and artifact.get("marker") != expected_marker:
                continue
            if artifact.get("kind") != eff["kind"]:
                continue
            if any(artifact.get(k) != v for k, v in eff["target"].items()):
                continue
            if marked is None or artifact.get("attempt_id") != marked:
                continue
            out.append(artifact)
        return out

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
            rejected_for = None
            # R-02/G-2: the result must be an INDEPENDENT OBSERVATION, attested by a source
            # this channel trusts, and the trusted observer is never the submit adapter.
            observation = result.get("observation")
            if not isinstance(observation, dict):
                rejected_for = "EVIDENCE_NOT_OBSERVED:no attested observation record"
            else:
                secret = self.trusted_observers.get(str(observation.get("observer_id")))
                if secret is None:
                    rejected_for = f"OBSERVER_NOT_TRUSTED:{observation.get('observer_id')!r}"
                elif observation.get("attestation") != attestation_for(observation, secret):
                    rejected_for = "OBSERVATION_ATTESTATION_INVALID"
                elif observation.get("complete") is not True or observation.get(
                        "cursor") != OBSERVATION_TERMINAL_CURSOR:
                    rejected_for = (
                        f"EVIDENCE_COMPLETENESS_UNPROVEN:cursor="
                        f"{observation.get('cursor')!r}")
            # An attempt id the CALLER put in the result is a self-assertion, not an
            # observation.  The ledger never reads it; its presence is recorded and refused.
            if rejected_for is None and result.get("attempt_id") is not None:
                rejected_for = "ATTEMPT_SELF_ASSERTED:the probe may not supply an attempt id"
            if rejected_for is None:
                found = list(observation.get("found") or [])
                probed_marker = observation.get("marker")
                if expected_marker is not None and probed_marker != expected_marker:
                    rejected_for = f"PROBE_WRONG_MARKER:{probed_marker!r}"
            else:
                found, probed_marker = [], None

            marked_attempt = eff.get("marked_attempt_id")

            def belongs(artifact: dict[str, Any]) -> bool:
                """Complete attribution only.  A MISSING field is a missing proof: an
                artifact that does not state its operation, every target key and the exact
                attempt it was created for is not evidence about this effect."""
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
                # R-02: the attempt is OBSERVED in the artifact the adapter stamped at
                # creation, never echoed back from a question the prober asked.
                if marked_attempt is None or artifact.get("attempt_id") != marked_attempt:
                    return False
                return True

            mine = [a for a in found if belongs(a)]
            foreign = [a for a in found if not belongs(a)]
            eff["last_probe_assessment"] = {
                "observed": rejected_for is None,
                "rejected_for": rejected_for,
                "observer_id": (observation or {}).get("observer_id")
                if isinstance(observation, dict) else None,
                "complete": bool(isinstance(observation, dict)
                                 and observation.get("complete") is True),
                "marker_matched": probed_marker == expected_marker if expected_marker else None,
                "matching": len(mine), "foreign": len(foreign),
            }
            if rejected_for is not None:
                # forged, echoed, unattested or partial: not evidence at all.  The outcome is
                # deliberately unchanged, so an uncertain effect stays uncertain and halted.
                effects[effect_id] = eff
                rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
                self._recompute_halt(state)
                return state
            provenance = dict(observation)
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
                        eff["confirmed_by"] = {"observation": provenance,
                                               "attempt_id": marked_attempt,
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
                         require_live_lease=True, require_owner_auth=True)

    def reconcile_conflict(self, fence: int, request_id: str, effect_id: str, *,
                           reconciliation: dict[str, Any],
                           owner_token: str | None = None) -> dict[str, Any]:
        """I13: the ONLY way a conflict stops blocking, and it is a human decision.

        The record keeps who decided, on what evidence, and which artifact is authoritative.
        Nothing here contacts any service; the decision is supplied from outside.
        """
        def mutate(state):
            for field in ("decided_by", "decision", "evidence"):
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
            decision = reconciliation["decision"]
            if decision not in ("accept_artifact", "treat_as_failed"):
                raise ConflictUnresolved(f"RECONCILIATION_REFUSED:{decision}")
            if decision == "accept_artifact" and not reconciliation.get(
                    "authoritative_artifact"):
                raise ConflictUnresolved("RECONCILIATION_INCOMPLETE:authoritative_artifact")
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            if not eff.get("conflict_seen"):
                raise ConflictUnresolved(f"NO_CONFLICT_TO_RECONCILE:{effect_id}")
            # R-02/R-05: BOTH dispositions are authority-restoring -- accepting an artifact
            # completes the effect, and treating it as failed makes a fresh effect legal --
            # so both require independently verified evidence about this exact attempt.
            observation = self._verified_citation(eff, ev["probe_ref"])
            mine = self._artifacts_of_this_attempt(eff, observation)
            if decision == "accept_artifact":
                ids = [a.get("id") for a in mine]
                if reconciliation["authoritative_artifact"] not in ids:
                    raise ConflictUnresolved(
                        f"AUTHORITATIVE_ARTIFACT_NOT_OBSERVED:"
                        f"{reconciliation['authoritative_artifact']!r} not in {ids}")
            else:
                if mine:
                    raise ConflictUnresolved(
                        f"CANNOT_TREAT_AS_FAILED:{len(mine)} artifact(s) of this attempt were "
                        f"observed")
            eff["conflict_reconciled"] = {
                "decided_by": reconciliation["decided_by"],
                "decision": decision,
                "evidence": reconciliation["evidence"],
                "authoritative_artifact": reconciliation.get("authoritative_artifact"),
                "observation_attestation": observation.get("attestation"),
                "at": self.clock.time(),
            }
            eff["outcome"] = (CONFIRMED if decision == "accept_artifact"
                              else DEFINITIVELY_REJECTED)
            eff["artifact"] = reconciliation.get("authoritative_artifact")
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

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
                         require_live_lease=True, require_owner_auth=True)

    def record_definitive_rejection(self, fence: int, request_id: str, effect_id: str,
                                    *, contract: str, evidence: dict[str, Any] | None = None,
                                    owner_token: str | None = None) -> dict[str, Any]:
        """A terminal downstream rejection whose contract excludes deferred completion.

        R-02: a rejection is authority-restoring -- it makes a fresh effect legal -- so the
        adapter's own exception text is not enough.  The contract must be one this ledger
        recognises AND a trusted, complete observation must show that no artifact of this
        exact attempt exists.  Absence alone never proves failure: both are required.
        """
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            ev = dict(evidence or {})
            if ev.get("contract_id") not in RECOGNISED_REJECTION_CONTRACTS:
                raise EvidenceRejected(
                    f"REJECTION_CONTRACT_UNRECOGNISED:{ev.get('contract_id')!r}")
            if eff.get("issue_attempted"):
                if ev.get("attempt_id") != eff.get("marked_attempt_id"):
                    raise EvidenceRejected(
                        f"REJECTION_ATTEMPT_MISMATCH:{ev.get('attempt_id')}!="
                        f"{eff.get('marked_attempt_id')}")
                if not ev.get("probe_ref"):
                    raise EvidenceRejected("REJECTION_UNVERIFIED:no observation cited")
                observation = self._verified_citation(eff, ev["probe_ref"])
                mine = self._artifacts_of_this_attempt(eff, observation)
                if mine:
                    raise EvidenceRejected(
                        f"REJECTION_CONTRADICTED:{len(mine)} artifact(s) of this attempt exist")
                eff["rejection_observation"] = observation.get("attestation")
            eff["outcome"] = DEFINITIVELY_REJECTED
            eff["rejection_contract"] = contract
            eff["rejection_contract_id"] = ev.get("contract_id")
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True, require_owner_auth=True)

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
            # IR-005: latch it, so no later recomputation from effect outcomes can erase an
            # explicit STOP.  Nothing in this prototype clears the latch: resuming is a
            # separate, authenticated decision that is deliberately out of scope here.
            state["halt_latched"] = True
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
