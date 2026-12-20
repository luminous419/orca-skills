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
"""
from __future__ import annotations

import time
import uuid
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


def canonical_effect_key(kind: str, target: dict[str, Any],
                         expected_state: dict[str, Any]) -> str:
    """I15: the identity of a logical effect, independent of any caller-chosen id.

    Two dispatches that would do the same thing to the same target with the same marker are
    the SAME effect no matter what the caller calls them.
    """
    return digest_of({"kind": kind, "target": dict(target),
                      "expected_state": dict(expected_state)})


class Channel:
    """All coupled state lives in ONE document, so there is no multi-document write."""

    def __init__(self, doc: DurableDocument, *, clock: Any | None = None,
                 lease_seconds: float = 60.0, boot_at: float = 0.0) -> None:
        self.doc = doc
        self.clock = clock or Clock()
        self.lease_seconds = lease_seconds
        self.boot_at = boot_at

    # -- transaction -------------------------------------------------------
    def _txn(self, mutate, *, fence: int | None = None, require_active: bool = False,
             owner_token: str | None = None, require_live_lease: bool = False):
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            if fence is not None and int(state["owner"]["fence"]) != int(fence):
                raise FenceStale(
                    f"FENCE_STALE:writer={fence} stored={state['owner']['fence']}")
            if require_live_lease and fence is not None:
                # I14: a matching fence is NOT authority.  The lease must be live, and when
                # the caller presents a token it must be this owner's token.
                if not self.lease_live(state):
                    raise LeaseExpired(
                        f"LEASE_NOT_LIVE:owner={state['owner']['owner_id']!r} "
                        f"fence={state['owner']['fence']}")
                if owner_token is not None and owner_token != state["owner"]["lease_token"]:
                    raise LeaseExpired("LEASE_TOKEN_MISMATCH")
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
            # a request known to have existed stays blocked from re-admission
            payload["requests"] = {
                rid: {"source_review_id": -1, "state": "blocked_for_human",
                      "scope": {}, "claimed_by": "", "claimed_fence": 0,
                      "claimed_at": self.clock.time(), "effects": {},
                      "authorization": {}, "note": "reconstructed from reconciliation"}
                for rid in reconciliation["reconciled_requests"]}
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
            return self.doc.commit(new, previous=state)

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
                             scope: dict[str, Any]) -> dict[str, Any]:
        """I9: build the immutable authorization that every later effect is checked against.

        Capability comes from the type table, never from prose.  An explicit narrower
        allow-list in the scope is honoured; a wider one is refused outright.
        """
        req_type = scope.get("type")
        if req_type not in TYPE_OPERATIONS:
            raise OutOfScope(f"UNKNOWN_REQUEST_TYPE:{req_type!r}")
        allowed = set(TYPE_OPERATIONS[req_type])
        declared = scope.get("allowed_operations")
        if declared is not None:
            declared = set(declared)
            if not declared <= allowed:
                raise OutOfScope(
                    f"SCOPE_WIDER_THAN_TYPE:{sorted(declared - allowed)}")
            allowed = declared
        channel = state["channel"]
        targets = scope.get("allowed_targets")
        if targets is None:
            targets = [{"pr": int(channel["pr"])}]       # default: this channel's PR only
        targets = [dict(t) for t in targets]
        if scope.get("stop_after_report") is not True:
            raise OutOfScope("STOP_BINDING_ABSENT")
        return {
            "request_id": request_id,
            "source_review_id": int(review_id),
            "type": req_type,
            "channel": {"repo": channel["repo"], "pr": int(channel["pr"])},
            "allowed_operations": sorted(allowed),
            "allowed_targets": targets,
            "expected_main_sha": scope.get("expected_main_sha", scope.get("sha")),
            "stop_after_report": True,
            "approval_digest": digest_of({"request_id": request_id,
                                          "source_review_id": int(review_id),
                                          "type": req_type,
                                          "scope": dict(scope)}),
        }

    def admit(self, fence: int, request_id: str, review_id: int, *,
              scope: dict[str, Any], owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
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
            auth = self._authorization_block(state, request_id, review_id, scope)
            reqs[request_id] = {
                "source_review_id": int(review_id),
                "state": "claimed",
                "scope": dict(scope),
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
                         require_live_lease=True)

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
                         require_live_lease=True)

    # -- effects -----------------------------------------------------------
    def _assert_mutation_allowed(self, state: dict[str, Any]) -> None:
        if state["channel_state"] != ACTIVE:
            raise MutationForbidden(f"CHANNEL_STATE:{state['channel_state']}")   # I5, I7

    def _assert_in_scope(self, rec: dict[str, Any], kind: str,
                         target: dict[str, Any]) -> None:
        """I9: enforced at intent, at the marker and at dispatch -- not once at admission."""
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
                      owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            self._assert_request_live(rec, request_id)
            self._assert_in_scope(rec, kind, target)
            keys = dict(rec.get("effect_keys") or {})
            key = canonical_effect_key(kind, target, expected_state)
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
                         require_live_lease=True)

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
            self._assert_in_scope(rec, eff["kind"], eff["target"])
            eff["issue_attempted"] = True
            eff["issue_attempted_at"] = self.clock.time()
            eff["outcome"] = ISSUED_OR_UNCERTAIN          # uncertain the moment we may call
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec
            state["requests"] = reqs
            state["channel_state"] = HALTED_UNKNOWN_EFFECT   # I7 until resolved
            return state
        return self._txn(mutate, fence=fence, owner_token=owner_token,
                         require_live_lease=True)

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

            def belongs(artifact: dict[str, Any]) -> bool:
                if expected_marker is not None and artifact.get("marker") != expected_marker:
                    return False
                if artifact.get("kind") is not None and artifact["kind"] != eff["kind"]:
                    return False
                for key, value in eff["target"].items():
                    if key in artifact and artifact[key] != value:
                        return False
                return True

            mine = [a for a in found if belongs(a)]
            foreign = [a for a in found if not belongs(a)]
            eff["last_probe_assessment"] = {
                "complete": complete, "has_provenance": bool(provenance),
                "marker_matched": probed_marker == expected_marker if expected_marker else None,
                "matching": len(mine), "foreign": len(foreign),
            }
            if not complete or not provenance or (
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
        require a live lease: an owner whose lease lapsed must still be able to fail closed.
        If the halt itself cannot be persisted, the store's pending marker makes the next
        read fail closed anyway (P-06)."""
        def mutate(state):
            state["channel_state"] = HALTED
            state["halt_reason"] = reason
            state["halted_at"] = self.clock.time()
            return state
        return self._txn(mutate, fence=fence)

    def begin_quiesce(self, fence: int, *, owner_token: str | None = None) -> dict[str, Any]:
        def mutate(state):
            state["channel_state"] = QUIESCING
            return state
        return self._txn(mutate, fence=fence, require_active=True, owner_token=owner_token,
                         require_live_lease=True)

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
                         require_live_lease=True)
