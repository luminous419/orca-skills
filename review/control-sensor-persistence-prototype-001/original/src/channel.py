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
"""
from __future__ import annotations

import time
import uuid
from typing import Any

from store import DurableDocument, StoreError

ACTIVE = "active"
QUIESCING = "quiescing"
FROZEN = "frozen"
HALTED = "halted"
HALTED_UNKNOWN_EFFECT = "halted_unknown_effect"

TERMINAL_REQUEST_STATES = {"completed", "blocked_for_human", "failed", "not_a_request"}

# effect outcomes
CONFIRMED = "confirmed"
NOT_ISSUED_PROVEN = "not_issued_proven"
DEFINITIVELY_REJECTED = "definitively_rejected"
ISSUED_OR_UNCERTAIN = "issued_or_uncertain"
CONFLICTING = "conflicting"
PENDING = "pending"

FRESH_EFFECT_ALLOWED_FROM = {NOT_ISSUED_PROVEN, DEFINITIVELY_REJECTED}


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


class AlreadyAdmitted(ChannelError):
    pass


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
        "boot_at": 0.0,
    }


class Channel:
    """All coupled state lives in ONE document, so there is no multi-document write."""

    def __init__(self, doc: DurableDocument, *, clock: Any | None = None,
                 lease_seconds: float = 60.0, boot_at: float = 0.0) -> None:
        self.doc = doc
        self.clock = clock or Clock()
        self.lease_seconds = lease_seconds
        self.boot_at = boot_at

    # -- transaction -------------------------------------------------------
    def _txn(self, mutate, *, fence: int | None = None, require_active: bool = False):
        with self.doc.section.locked():
            state = self.doc.read()
            if state is None:
                raise ChannelError("UNINITIALISED")
            if fence is not None and int(state["owner"]["fence"]) != int(fence):
                raise FenceStale(
                    f"FENCE_STALE:writer={fence} stored={state['owner']['fence']}")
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
        with self.doc.section.locked():
            if self.doc.read() is not None:
                raise ChannelError("ALREADY_INITIALISED")
            payload = _empty(repo, pr)
            payload["boot_at"] = self.boot_at
            return self.doc.commit(payload, previous=None)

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

    def renew(self, fence: int) -> dict[str, Any]:
        def mutate(state):
            state["owner"] = dict(state["owner"])
            state["owner"]["renewed_at"] = self.clock.time()
            return state
        return self._txn(mutate, fence=fence)

    # -- requests ----------------------------------------------------------
    def admit(self, fence: int, request_id: str, review_id: int, *,
              scope: dict[str, Any]) -> dict[str, Any]:
        def mutate(state):
            reqs = dict(state["requests"])
            existing = reqs.get(request_id)
            if existing is not None:
                if int(existing["source_review_id"]) != int(review_id):
                    raise AlreadyAdmitted(
                        f"CONFLICTING_IDENTITY:{request_id}:{existing['source_review_id']}!={review_id}")
                raise AlreadyAdmitted(f"ALREADY_SEEN:{request_id}:{existing['state']}")
            for rid, rec in reqs.items():
                if rec["state"] not in TERMINAL_REQUEST_STATES:
                    raise AlreadyAdmitted(f"NON_TERMINAL_PRESENT:{rid}")
            reqs[request_id] = {
                "source_review_id": int(review_id),
                "state": "claimed",
                "scope": dict(scope),
                "claimed_by": state["owner"]["claimant_id"],
                "claimed_fence": int(state["owner"]["fence"]),
                "claimed_at": self.clock.time(),
                "effects": {},
            }
            state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence, require_active=True)

    def set_request_state(self, fence: int, request_id: str, value: str) -> dict[str, Any]:
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id])
            rec["state"] = value
            reqs[request_id] = rec
            state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence)

    # -- effects -----------------------------------------------------------
    def _assert_mutation_allowed(self, state: dict[str, Any]) -> None:
        if state["channel_state"] != ACTIVE:
            raise MutationForbidden(f"CHANNEL_STATE:{state['channel_state']}")   # I5, I7


    def _recompute_halt(self, state: dict[str, Any]) -> None:
        """halted_unknown_effect stands while ANY effect is uncertain or conflicting (I7).

        It is cleared only by positive evidence or a provable not-issued/rejected outcome,
        never by elapsed time and never by a negative lookup.
        """
        blocking = [eid
                    for rec in state["requests"].values()
                    for eid, eff in rec["effects"].items()
                    if eff["outcome"] in (ISSUED_OR_UNCERTAIN, CONFLICTING)]
        if blocking:
            state["channel_state"] = HALTED_UNKNOWN_EFFECT
        elif state["channel_state"] == HALTED_UNKNOWN_EFFECT:
            state["channel_state"] = ACTIVE

    def record_intent(self, fence: int, request_id: str, effect_id: str, *,
                      kind: str, target: dict[str, Any],
                      expected_state: dict[str, Any]) -> dict[str, Any]:
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            if effect_id in effects:
                prior = effects[effect_id]
                if prior["outcome"] not in FRESH_EFFECT_ALLOWED_FROM:
                    raise MutationForbidden(
                        f"EFFECT_NOT_REISSUABLE:{effect_id}:{prior['outcome']}")
            effects[effect_id] = {
                "kind": kind, "target": dict(target),
                "expected_state": dict(expected_state),
                "intent_recorded_at": self.clock.time(),
                "issue_attempted": False,
                "outcome": PENDING,
                "probes": [], "artifact": None,
            }
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            return state
        return self._txn(mutate, fence=fence)

    def mark_issue_attempted(self, fence: int, request_id: str, effect_id: str) -> dict[str, Any]:
        """Written durably INSIDE a fence-checked transaction BEFORE the call is entered.

        A stale owner cannot write this, so by construction it must abort before calling.
        This is what makes NOT_ISSUED_PROVEN provable from the record.
        """
        def mutate(state):
            self._assert_mutation_allowed(state)
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            eff["issue_attempted"] = True
            eff["issue_attempted_at"] = self.clock.time()
            eff["outcome"] = ISSUED_OR_UNCERTAIN          # uncertain the moment we may call
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec
            state["requests"] = reqs
            state["channel_state"] = HALTED_UNKNOWN_EFFECT   # I7 until resolved
            return state
        return self._txn(mutate, fence=fence)

    def record_probe(self, fence: int, request_id: str, effect_id: str,
                     result: dict[str, Any]) -> dict[str, Any]:
        """Record a probe.  A negative probe NEVER changes the outcome (I6)."""
        def mutate(state):
            reqs = dict(state["requests"])
            rec = dict(reqs[request_id]); effects = dict(rec["effects"])
            eff = dict(effects[effect_id])
            eff["probes"] = list(eff["probes"]) + [dict(result)]
            found = result.get("found") or []
            if len(found) > 1:
                eff["outcome"] = CONFLICTING
            elif len(found) == 1:
                artifact = found[0]
                if artifact.get("state") == eff["expected_state"].get("state"):
                    eff["outcome"] = CONFIRMED
                    eff["artifact"] = artifact.get("id")
                else:
                    eff["outcome"] = CONFLICTING
            # negative: deliberately unchanged
            effects[effect_id] = eff
            rec["effects"] = effects; reqs[request_id] = rec; state["requests"] = reqs
            self._recompute_halt(state)
            return state
        return self._txn(mutate, fence=fence)

    def record_not_issued(self, fence: int, request_id: str, effect_id: str) -> dict[str, Any]:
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
        return self._txn(mutate, fence=fence)

    def record_definitive_rejection(self, fence: int, request_id: str, effect_id: str,
                                    *, contract: str) -> dict[str, Any]:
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
        return self._txn(mutate, fence=fence)

    # -- channel state -----------------------------------------------------
    def halt(self, fence: int, reason: str) -> dict[str, Any]:
        def mutate(state):
            state["channel_state"] = HALTED
            state["halt_reason"] = reason
            state["halted_at"] = self.clock.time()
            return state
        return self._txn(mutate, fence=fence)

    def begin_quiesce(self, fence: int) -> dict[str, Any]:
        def mutate(state):
            state["channel_state"] = QUIESCING
            return state
        return self._txn(mutate, fence=fence, require_active=True)

    def freeze(self, fence: int) -> dict[str, Any]:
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
            state["channel_state"] = FROZEN
            state["frozen_at"] = self.clock.time()
            from store import digest_of
            state["frozen_digest"] = digest_of(state["requests"])
            return state
        return self._txn(mutate, fence=fence)
