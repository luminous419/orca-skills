"""Claim-before-issue executor.  Two deterministic pause points, exactly where the review
said the hazard lives:

  PAUSE_BEFORE_MARKER  after the intent record, before the durable issue_attempted marker.
  PAUSE_AFTER_MARKER   after the marker, before the external call is entered.

The design claim being tested is narrow and is NOT that a local checkpoint removes the
second window.  It is:
  * at PAUSE_BEFORE_MARKER a stale owner can be stopped completely, because writing the
    marker is a fence-checked transaction it will fail;
  * at PAUSE_AFTER_MARKER the owner may already be about to call, so the effect is recorded
    uncertain from that moment and the channel halts; nothing can promote it except a
    positive probe.

Candidate 002: the dispatch gate (P-01, P-02, P-10).  Immediately before the call is
entered the executor re-reads the committed ledger and refuses unless, at that moment, the
operation and target are inside the request's immutable authorization, the request is still
live, and this effect is the canonical owner of its operation identity.  A caller cannot
obtain a dispatch the ledger does not authorise, whatever it passes in.
"""
from __future__ import annotations

from typing import Any

import channel as ch
from ports import DefinitiveRejection

PAUSE_BEFORE_MARKER = "before_marker"
PAUSE_AFTER_MARKER = "after_marker"


class StaleOwnerStopped(Exception):
    """A stale owner aborted before entering the call.  No external call was made."""


class DispatchRefused(Exception):
    """The committed ledger does not authorise this dispatch.  No call was made."""


class Executor:
    def __init__(self, chan: ch.Channel, external: Any, *, barriers: dict[str, Any] | None = None) -> None:
        self.chan = chan
        self.external = external
        self.barriers = barriers or {}

    def _pause(self, name: str) -> None:
        bar = self.barriers.get(name)
        if bar is not None:
            bar.wait()

    def _gate(self, request_id: str, effect_id: str, kind: str,
              target: dict[str, Any], expected_state: dict[str, Any],
              preconditions: dict[str, Any] | None, attempt_id: str) -> None:
        """Last check before the call, read from the committed document, not from arguments.

        R-06: it is not enough that the arguments look permissible.  The committed ledger
        must still say that THIS effect is the canonical owner of this operation identity,
        that it was marked for THIS attempt, and that its outcome is the uncertain state the
        marker just wrote -- not confirmed, not conflicting, not superseded by a later
        attempt.  This narrows the window between the check and the call; it does NOT close
        it, and nothing here should be read as claiming that it does.
        """
        state = self.chan.snapshot()
        rec = state["requests"].get(request_id)
        if rec is None:
            raise DispatchRefused(f"UNKNOWN_REQUEST:{request_id}")
        if rec["state"] in ch.TERMINAL_REQUEST_STATES:
            raise DispatchRefused(f"REQUEST_TERMINAL:{request_id}:{rec['state']}")
        auth = rec.get("authorization") or {}
        if not auth:
            raise DispatchRefused("NO_AUTHORIZATION_BOUND")
        if kind not in auth.get("allowed_operations", []):
            raise DispatchRefused(
                f"OPERATION_NOT_PERMITTED:{auth.get('type')}:{kind}")
        if not any(all(target.get(k) == v for k, v in allowed.items())
                   for allowed in auth.get("allowed_targets", [])):
            raise DispatchRefused(f"TARGET_NOT_PERMITTED:{target}")
        pre = dict(preconditions or {})
        if kind in ch.SHA_BOUND_OPERATIONS and not pre.get("head_sha"):
            raise DispatchRefused(f"PRECONDITION_ABSENT:{kind}")
        if pre.get("head_sha") is not None and pre["head_sha"] != auth.get("expected_main_sha"):
            raise DispatchRefused(
                f"PRECONDITION_SHA_MISMATCH:{pre['head_sha']}!={auth.get('expected_main_sha')}")
        eff = rec["effects"].get(effect_id)
        if eff is None:
            raise DispatchRefused(f"NO_INTENT_RECORDED:{effect_id}")
        key = ch.canonical_effect_key(kind, target, expected_state, pre)
        owner_of_key = (rec.get("effect_keys") or {}).get(key)
        if owner_of_key != effect_id:
            raise DispatchRefused(f"NOT_CANONICAL_OWNER:{effect_id}~{owner_of_key}")
        if eff.get("attempt_id") != attempt_id:
            raise DispatchRefused(
                f"SUPERSEDED_ATTEMPT:{effect_id}:{eff.get('attempt_id')}!={attempt_id}")
        if eff.get("marked_attempt_id") != attempt_id:
            raise DispatchRefused(
                f"ATTEMPT_NOT_MARKED:{effect_id}:{eff.get('marked_attempt_id')}")
        if eff.get("outcome") != ch.ISSUED_OR_UNCERTAIN:
            raise DispatchRefused(f"NOT_DISPATCHABLE:{effect_id}:{eff.get('outcome')}")
        if eff.get("conflict_seen") and not eff.get("conflict_reconciled"):
            raise DispatchRefused(f"CONFLICT_STANDS:{effect_id}")

    def issue(self, fence: int, request_id: str, effect_id: str, *, kind: str,
              target: dict[str, Any], expected_state: dict[str, Any],
              artifact: dict[str, Any], reveal_after: int = 0,
              duplicate: bool = False, owner_token: str | None = None,
              preconditions: dict[str, Any] | None = None) -> str:
        committed = self.chan.record_intent(
            fence, request_id, effect_id, kind=kind, target=target,
            expected_state=expected_state, preconditions=preconditions,
            owner_token=owner_token)
        attempt_id = committed["requests"][request_id]["effects"][effect_id]["attempt_id"]
        self._pause(PAUSE_BEFORE_MARKER)
        try:
            self.chan.mark_issue_attempted(fence, request_id, effect_id,
                                           owner_token=owner_token)
        except (ch.FenceStale, ch.MutationForbidden) as exc:
            raise StaleOwnerStopped(str(exc)) from exc
        self._pause(PAUSE_AFTER_MARKER)
        self._gate(request_id, effect_id, kind, target, expected_state, preconditions,
                   attempt_id)
        # the artifact carries the state it was created against, so a later probe can tell
        # whether the thing it found belongs to THIS attempt (R-02)
        stamped = {**artifact, **dict(preconditions or {})}
        try:
            return self.external.submit(kind, target, stamped,
                                        reveal_after=reveal_after, duplicate=duplicate)
        except DefinitiveRejection as exc:
            self.chan.record_definitive_rejection(fence, request_id, effect_id,
                                                  contract=str(exc),
                                                  owner_token=owner_token)
            raise

    def probe_once(self, fence: int, request_id: str, effect_id: str, marker: str, *,
                   owner_token: str | None = None) -> dict[str, Any]:
        """The probe is asked about a specific committed attempt, and the result says so."""
        eff = self.chan.snapshot()["requests"][request_id]["effects"][effect_id]
        attempt_id = eff.get("marked_attempt_id", eff.get("attempt_id"))
        result = self.external.probe(marker, attempt_id=attempt_id)
        self.chan.record_probe(fence, request_id, effect_id, result,
                               owner_token=owner_token)
        return result
