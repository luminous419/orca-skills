"""Fake effect port, observation log, and a LEGACY poller modelled as an unfenced component.

Nothing here touches a network, a credential, a real repository or a real scheduler.  The
"external system" is an in-memory table.  Deterministic barriers let a test pause an actor
at exactly the two distinct stale-owner positions the review named.
"""
from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class FakeExternal:
    """In-memory stand-in for the external system.  Counts every call."""

    def __init__(self) -> None:
        self.artifacts: list[dict[str, Any]] = []
        self.calls: list[dict[str, Any]] = []
        self.delayed: list[dict[str, Any]] = []
        self.reject_next: str | None = None
        self.lock = threading.Lock()

    # a call that "lands" only after `reveal_after` probes: the delayed-completion case
    def submit(self, kind: str, target: dict[str, Any], artifact: dict[str, Any], *,
               reveal_after: int = 0, duplicate: bool = False) -> str:
        with self.lock:
            self.calls.append({"kind": kind, "target": dict(target)})
            if self.reject_next is not None:
                contract = self.reject_next
                self.reject_next = None
                raise DefinitiveRejection(contract)
            if reveal_after:
                self.delayed.append({"countdown": reveal_after, "artifact": dict(artifact)})
            else:
                self.artifacts.append(dict(artifact))
                if duplicate:
                    dup = dict(artifact); dup["id"] = artifact["id"] + "-dup"
                    self.artifacts.append(dup)
            return artifact["id"]

    def probe(self, marker: str) -> dict[str, Any]:
        """One complete listing.  Advances delayed submissions by exactly one tick."""
        with self.lock:
            still: list[dict[str, Any]] = []
            for pending in self.delayed:
                pending["countdown"] -= 1
                if pending["countdown"] <= 0:
                    self.artifacts.append(pending["artifact"])
                else:
                    still.append(pending)
            self.delayed = still
            found = [a for a in self.artifacts if a.get("marker") == marker]
            return {"complete": True, "found": [dict(a) for a in found]}

    @property
    def call_count(self) -> int:
        return len(self.calls)


class DefinitiveRejection(Exception):
    """A terminal downstream rejection whose contract excludes deferred completion."""


class Barrier:
    """A named pause point a test can open on demand."""

    def __init__(self) -> None:
        self.reached = threading.Event()
        self.release = threading.Event()

    def wait(self) -> None:
        self.reached.set()
        self.release.wait(timeout=5.0)

    def open(self) -> None:
        self.release.set()


class ObservationLog:
    """Append-only, NON-authoritative.  A torn final line is skipped, not repaired.

    It can never authorise or complete anything: entries carry only a classification drawn
    from the observation vocabulary, and "completed" is deliberately not in it.
    """

    CLASSES = {"observed", "pending_classification", "not_a_request", "request_candidate"}

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def append(self, event: dict[str, Any]) -> None:
        assert event["classification"] in self.CLASSES, "observations cannot be completed"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, sort_keys=True) + "\n")
            handle.flush()

    def read(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        out: list[dict[str, Any]] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue                     # torn tail: legible partial line, skipped
        return out

    def cursor(self) -> set[tuple[str, int]]:
        return {(e["kind"], int(e["id"])) for e in self.read()}


class LegacyPoller:
    """The current session-only poller, modelled honestly: it NEVER reads the new store.

    No flag inside state.json can stop it.  The only stop proof is external and manual.
    """

    def __init__(self) -> None:
        self.cancelled = False
        self.session_ended = False
        self.monitor_only = False
        self.admissions: list[str] = []
        self.in_flight: list[str] = []
        self.queued_callbacks = 0
        self.ticks_observed_after_cancel = 0

    def tick(self, request_id: str | None = None, *, store_state: Any = None) -> str:
        """store_state is accepted and deliberately IGNORED, which is the whole point."""
        if self.cancelled:
            self.ticks_observed_after_cancel += 1
        if self.monitor_only or self.session_ended:
            return "observed_only"
        if request_id is None:
            return "idle"
        self.admissions.append(request_id)
        self.in_flight.append(request_id)
        return "admitted"

    def finish(self, request_id: str) -> None:
        if request_id in self.in_flight:
            self.in_flight.remove(request_id)

    def cancel(self) -> None:
        self.cancelled = True
        self.monitor_only = True

    def job_list(self) -> list[str]:
        return [] if self.cancelled else ["c6859b7d"]

    def stop_proof(self, *, quiet_intervals_observed: int, required_intervals: int,
                   uncertain_effects: int) -> dict[str, Any]:
        """All four parts required.  A quiet interval or a label alone is NOT proof."""
        parts = {
            "protocol_quiescent": not self.in_flight and uncertain_effects == 0,
            "job_cancelled_and_absent": self.cancelled and "c6859b7d" not in self.job_list(),
            "no_tick_for_window": quiet_intervals_observed >= required_intervals,
            "session_ended_or_monitor_only": self.session_ended or self.monitor_only,
        }
        return {"parts": parts, "proven": all(parts.values())}
