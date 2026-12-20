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
"""
from __future__ import annotations

from typing import Any

import channel as ch
from ports import DefinitiveRejection

PAUSE_BEFORE_MARKER = "before_marker"
PAUSE_AFTER_MARKER = "after_marker"


class StaleOwnerStopped(Exception):
    """A stale owner aborted before entering the call.  No external call was made."""


class Executor:
    def __init__(self, chan: ch.Channel, external: Any, *, barriers: dict[str, Any] | None = None) -> None:
        self.chan = chan
        self.external = external
        self.barriers = barriers or {}

    def _pause(self, name: str) -> None:
        bar = self.barriers.get(name)
        if bar is not None:
            bar.wait()

    def issue(self, fence: int, request_id: str, effect_id: str, *, kind: str,
              target: dict[str, Any], expected_state: dict[str, Any],
              artifact: dict[str, Any], reveal_after: int = 0,
              duplicate: bool = False) -> str:
        self.chan.record_intent(fence, request_id, effect_id, kind=kind, target=target,
                                expected_state=expected_state)
        self._pause(PAUSE_BEFORE_MARKER)
        try:
            self.chan.mark_issue_attempted(fence, request_id, effect_id)
        except (ch.FenceStale, ch.MutationForbidden) as exc:
            raise StaleOwnerStopped(str(exc)) from exc
        self._pause(PAUSE_AFTER_MARKER)
        try:
            return self.external.submit(kind, target, artifact,
                                        reveal_after=reveal_after, duplicate=duplicate)
        except DefinitiveRejection as exc:
            self.chan.record_definitive_rejection(fence, request_id, effect_id,
                                                  contract=str(exc))
            raise

    def probe_once(self, fence: int, request_id: str, effect_id: str, marker: str) -> dict[str, Any]:
        result = self.external.probe(marker)
        self.chan.record_probe(fence, request_id, effect_id, result)
        return result
