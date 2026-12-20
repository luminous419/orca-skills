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


# R-06: the dispatch gate now lives in the ledger, as one conditional durable transaction
# (``Channel.consume_dispatch``).  The executor re-exports the refusal so existing callers
# and tests keep one name for "the ledger refused and no call was made".
DispatchRefused = ch.DispatchRefused


class Executor:
    def __init__(self, chan: ch.Channel, external: Any, *,
                 barriers: dict[str, Any] | None = None, observer: Any = None) -> None:
        self.chan = chan
        self.external = external
        self.barriers = barriers or {}
        # R-02: the independently trusted observation source, when one exists.  The submit
        # adapter is never it.
        self.observer = observer

    def _pause(self, name: str) -> None:
        bar = self.barriers.get(name)
        if bar is not None:
            bar.wait()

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
        # R-06: one conditional durable transaction checks every condition AND consumes the
        # dispatch capability.  A stale owner, a concurrent caller holding the same attempt
        # and a delayed caller holding a superseded one are all refused here, and the
        # consumption stamp is durable before the call below is entered.
        self.chan.consume_dispatch(fence, request_id, effect_id, attempt_id=attempt_id,
                                   kind=kind, target=target,
                                   expected_state=expected_state,
                                   preconditions=preconditions, owner_token=owner_token)
        # R-02: the artifact carries the state it was created against AND the exact attempt,
        # so a later independent observation returns the attempt as OBSERVED content instead
        # of echoing back a value the prober supplied.
        stamped = {**artifact, **dict(preconditions or {}), "attempt_id": attempt_id}
        try:
            return self.external.submit(kind, target, stamped,
                                        reveal_after=reveal_after, duplicate=duplicate)
        except DefinitiveRejection:
            # R-02 correction: candidate 003 recorded the adapter's own exception text as a
            # TERMINAL outcome.  An adapter is untrusted, so its claim cannot by itself end
            # an effect; the attempt stays uncertain and halted until an authenticated owner
            # records the rejection with a recognised contract AND an independently observed
            # complete listing showing that nothing of this attempt exists.
            raise

    def probe_once(self, fence: int, request_id: str, effect_id: str, marker: str, *,
                   owner_token: str | None = None, observer: Any = None) -> dict[str, Any]:
        """Observe, then record.

        R-02/G-2: the prober asks ONLY about the marker.  It does not tell the observation
        source which attempt it hopes to find, so a returned attempt id is something the
        observer saw rather than something it was handed.  When an independently trusted
        observer is supplied the ledger can verify the result; with the bare adapter it
        cannot, and the evidence is recorded and refused.
        """
        source = observer if observer is not None else (self.observer or self.external)
        result = (source.observe(marker) if hasattr(source, "observe")
                  else source.probe(marker))
        self.chan.record_probe(fence, request_id, effect_id, result,
                               owner_token=owner_token)
        return result
