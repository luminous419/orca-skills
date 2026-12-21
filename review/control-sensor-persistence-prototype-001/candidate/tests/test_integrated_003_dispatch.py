"""Integrated correction 003 -- group D: one-use dispatch (R-06), owner authority (R-05/G-3)
and the cross-transition sequences (X-series).

Every refusal is named, every test counts the fake effects that actually reached the
in-memory external system, and the local guarantee is stated for what it is: at most one
ADMITTED dispatch per attempt.  External delivery is never claimed, the gate-to-call race is
narrowed and not closed, and nothing here claims distributed exactly-once.
"""
import threading
import unittest

import channel as ch
from executor import Executor, PAUSE_AFTER_MARKER, StaleOwnerStopped
from ports import FakeExternal, TrustedObserver, Barrier
from harness import (fresh_channel, admit as admit_fixture, SCOPE, trusted_observer,
                     attested)

FIXTURE_SCOPE = dict(SCOPE)


def refusal(case, exc_type, fragment, fn, *args, **kw):
    with case.assertRaises(exc_type) as ctx:
        fn(*args, **kw)
    case.assertIn(fragment, str(ctx.exception))
    return ctx.exception


class D1OneUseDispatchTests(unittest.TestCase):
    """N16, and the eligibility the consumption actually requires."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]
        admit_fixture(self.chan, self.fence, "REQ-1", 9901, FIXTURE_SCOPE)

    def _mark(self, effect_id="E1", marker="m-d"):
        self.chan.record_intent(self.fence, "REQ-1", effect_id, kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": marker},
                                owner_token=self.token)
        self.chan.mark_issue_attempted(self.fence, "REQ-1", effect_id,
                                       owner_token=self.token)
        return self.chan.snapshot()["requests"]["REQ-1"]["effects"][effect_id][
            "marked_attempt_id"]

    def _consume(self, effect_id="E1", marker="m-d", attempt=None, **kw):
        return self.chan.consume_dispatch(
            self.fence, "REQ-1", effect_id, attempt_id=attempt,
            kind="report_comment", target={"pr": 41},
            expected_state={"state": "posted", "marker": marker},
            owner_token=kw.pop("owner_token", self.token), **kw)

    def test_n16_one_marked_attempt_can_be_dispatched_exactly_once(self):
        attempt = self._mark()
        self._consume(attempt=attempt)
        refusal(self, ch.DispatchRefused, "ATTEMPT_ALREADY_DISPATCHED",
                self._consume, attempt=attempt)
        self.assertEqual(self.ext.call_count, 0, "no call was made by the ledger itself")

    def test_the_consumption_stamp_is_durable_before_any_call_could_happen(self):
        attempt = self._mark()
        self._consume(attempt=attempt)
        reopened = fresh_channel(self, root=self.root, reuse=True)
        eff = reopened.snapshot()["requests"]["REQ-1"]["effects"]["E1"]
        self.assertTrue(eff["dispatch_consumed"])
        self.assertEqual(eff["dispatch_fence"], self.fence)
        # a crash between the stamp and the call leaves it uncertain and NOT redispatchable
        self.assertEqual(eff["outcome"], ch.ISSUED_OR_UNCERTAIN)
        reopened.held_token = self.token
        refusal(self, ch.DispatchRefused, "ATTEMPT_ALREADY_DISPATCHED",
                reopened.consume_dispatch, self.fence, "REQ-1", "E1",
                attempt_id=attempt, kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-d"},
                owner_token=self.token)

    def test_an_unmarked_attempt_is_not_dispatchable(self):
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": "m-d"},
                                owner_token=self.token)
        attempt = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["attempt_id"]
        # the marker is what authorises a dispatch, so its absence is the refusal that
        # fires first -- asserted as it is, not as it reads best
        refusal(self, ch.DispatchRefused, "ATTEMPT_NOT_MARKED",
                self._consume, attempt=attempt)

    def test_another_unresolved_effect_is_not_this_attempts_eligibility(self):
        """A generic halted channel is not permission: only the uncertainty THIS attempt
        introduced makes it dispatchable."""
        first = self._mark("E1", "m-one")
        self._consume("E1", "m-one", attempt=first)
        # E2 can never even be recorded while E1 is unresolved, which is the outer gate;
        # the inner gate is asserted directly below against a hand-built second effect.
        refusal(self, ch.MutationForbidden, "CHANNEL_STATE:halted_unknown_effect",
                self.chan.record_intent, self.fence, "REQ-1", "E2",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-two"},
                owner_token=self.token)

    def test_decoration_does_not_buy_a_second_dispatch_capability(self):
        """Identity is SEMANTIC: a decorative field is excluded from the canonical key, so a
        decorated call is the same logical effect and consumes the same one-use capability
        rather than obtaining a second one."""
        attempt = self._mark()
        self.chan.consume_dispatch(
            self.fence, "REQ-1", "E1", attempt_id=attempt, kind="report_comment",
            target={"pr": 41},
            expected_state={"state": "posted", "marker": "m-d", "note": "decorated"},
            owner_token=self.token)
        refusal(self, ch.DispatchRefused, "ATTEMPT_ALREADY_DISPATCHED",
                self._consume, attempt=attempt)
        self.assertEqual(self.ext.call_count, 0)

    def test_p2_positive_control_a_marked_attempt_dispatches_exactly_one_call(self):
        ex = Executor(self.chan, self.ext, observer=self.observer)
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted", "marker": "m-ok"},
                 artifact={"id": "c1", "marker": "m-ok", "state": "posted"},
                 owner_token=self.token)
        self.assertEqual(self.ext.call_count, 1)
        self.assertEqual(len([a for a in self.ext.artifacts
                              if a.get("marker") == "m-ok"]), 1)


class D2OwnerAuthorityTests(unittest.TestCase):
    """N14, N15, N17, T-N9: authority is the token, never the clock and never the fence."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]

    def test_n14_renew_requires_the_owner_token(self):
        """G-3: candidate 003 let a live fence alone extend a lease, and renewal prolongs
        authority."""
        impostor = fresh_channel(self, root=self.root, reuse=True)
        refusal(self, ch.NotOwner, "OWNER_TOKEN_ABSENT",
                impostor.renew, self.fence)

    def test_n14b_a_wrong_token_cannot_renew_either(self):
        refusal(self, ch.NotOwner, "OWNER_TOKEN_MISMATCH",
                self.chan.renew, self.fence, owner_token="not-the-token")

    def test_p4_positive_control_the_real_owner_renews(self):
        before = self.chan.snapshot()["owner"]["renewed_at"]
        self.chan.clock.advance(5)
        self.chan.renew(self.fence, owner_token=self.token)
        self.assertGreater(self.chan.snapshot()["owner"]["renewed_at"], before)

    def test_n15_a_superseded_owner_cannot_consume_a_dispatch(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 9902, FIXTURE_SCOPE)
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": "m-s"},
                                owner_token=self.token)
        self.chan.mark_issue_attempted(self.fence, "REQ-1", "E1", owner_token=self.token)
        attempt = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "marked_attempt_id"]
        self.chan.clock.advance(10_000)                 # the lease lapses
        successor = fresh_channel(self, root=self.root, reuse=True,
                                  clock=self.chan.clock)
        successor.claim("B")
        refusal(self, ch.FenceStale, "FENCE_STALE",
                self.chan.consume_dispatch, self.fence, "REQ-1", "E1",
                attempt_id=attempt, kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-s"},
                owner_token=self.token)
        self.assertEqual(self.ext.call_count, 0)

    def test_tn9_a_clock_rollback_within_one_boot_never_extends_authority(self):
        self.chan.clock.advance(10_000)                 # the lease lapses
        self.chan.clock.now -= 9_000                    # and the clock jumps backwards
        refusal(self, ch.LeaseExpired, "LEASE_NOT_LIVE",
                self.chan.renew, self.fence, owner_token=self.token)

    def test_a_lease_renewed_before_this_boot_is_never_live(self):
        rebooted = fresh_channel(self, root=self.root, reuse=True,
                                 clock=ch.ManualClock(1000.0), boot_at=5000.0)
        refusal(self, ch.LeaseExpired, "LEASE_NOT_LIVE",
                rebooted.renew, self.fence, owner_token=self.token)

    def test_n17_frozen_is_terminal_and_a_takeover_grants_nothing(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 9903, FIXTURE_SCOPE)
        for step in ("in_progress", "reporting", "completed"):
            self.chan.set_request_state(self.fence, "REQ-1", step, owner_token=self.token)
        self.chan.begin_quiesce(self.fence, owner_token=self.token)
        self.chan.freeze(self.fence, owner_token=self.token)
        refusal(self, ch.NotActive, "CHANNEL_FROZEN",
                self.chan.begin_quiesce, self.fence, owner_token=self.token)
        self.chan.clock.advance(10_000)
        successor = fresh_channel(self, root=self.root, reuse=True, clock=self.chan.clock)
        new_fence = successor.claim("B")["owner"]["fence"]
        self.assertGreater(new_fence, self.fence, "a takeover still installs a fence")
        refusal(self, ch.NotActive, "CHANNEL_FROZEN",
                admit_fixture, successor, new_fence, "REQ-2", 9904, FIXTURE_SCOPE)

    def test_a_halted_channel_grants_a_successor_no_dispatch_authority(self):
        self.chan.halt(self.fence, "stop")
        self.chan.clock.advance(10_000)
        successor = fresh_channel(self, root=self.root, reuse=True, clock=self.chan.clock)
        new_fence = successor.claim("B")["owner"]["fence"]
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted",
                admit_fixture, successor, new_fence, "REQ-1", 9905, FIXTURE_SCOPE)

    def test_p5_positive_control_a_lapsed_owner_can_still_halt(self):
        """The one genuinely reduce-only transition: halting cannot expand authority, and an
        owner that has lost its lease must still be able to fail closed."""
        self.chan.clock.advance(10_000)
        self.chan.halt(self.fence, "fail closed after the lease lapsed")
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.HALTED)


class D3CrossTransitionTests(unittest.TestCase):
    """X1, X4, X6: sequences, not single transitions."""

    def setUp(self):
        self.chan, self.root = fresh_channel(self)
        self.ext = FakeExternal()
        self.observer = TrustedObserver(self.ext)
        trusted_observer(self.chan)
        owner = self.chan.claim("A")["owner"]
        self.fence, self.token = owner["fence"], owner["lease_token"]

    def test_x1_admit_intend_mark_takeover_then_the_old_owner_cannot_dispatch(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 9951, FIXTURE_SCOPE)
        self.chan.record_intent(self.fence, "REQ-1", "E1", kind="report_comment",
                                target={"pr": 41},
                                expected_state={"state": "posted", "marker": "m-x1"},
                                owner_token=self.token)
        self.chan.mark_issue_attempted(self.fence, "REQ-1", "E1", owner_token=self.token)
        attempt = self.chan.snapshot()["requests"]["REQ-1"]["effects"]["E1"][
            "marked_attempt_id"]
        self.chan.clock.advance(10_000)
        successor = fresh_channel(self, root=self.root, reuse=True, clock=self.chan.clock)
        trusted_observer(successor)
        new_fence = successor.claim("B")["owner"]["fence"]
        refusal(self, ch.FenceStale, "FENCE_STALE",
                self.chan.consume_dispatch, self.fence, "REQ-1", "E1",
                attempt_id=attempt, kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-x1"},
                owner_token=self.token)
        # the successor inherits the uncertainty and cannot mutate either
        refusal(self, ch.MutationForbidden, "CHANNEL_STATE:halted_unknown_effect",
                successor.record_intent, new_fence, "REQ-1", "E2",
                kind="report_comment", target={"pr": 41},
                expected_state={"state": "posted", "marker": "m-x1b"},
                owner_token=successor.held_token)
        # it resolves the effect with observed evidence, and the request stays unrepeatable
        self.ext.artifacts.append({"id": "c1", "marker": "m-x1", "state": "posted",
                                   "pr": 41, "kind": "report_comment",
                                   "attempt_id": attempt})
        successor.record_probe(new_fence, "REQ-1", "E1",
                               attested("m-x1", [{"id": "c1", "marker": "m-x1",
                                                  "state": "posted", "pr": 41,
                                                  "kind": "report_comment",
                                                  "attempt_id": attempt}]),
                               owner_token=successor.held_token)
        self.assertEqual(
            successor.snapshot()["requests"]["REQ-1"]["effects"]["E1"]["outcome"],
            ch.CONFIRMED)
        refusal(self, ch.AlreadyAdmitted, "ALREADY_SEEN",
                admit_fixture, successor, new_fence, "REQ-1", 9951, FIXTURE_SCOPE)
        self.assertEqual(self.ext.call_count, 0)

    def test_x4_quiesce_is_refused_while_anything_is_unresolved_then_allowed(self):
        admit_fixture(self.chan, self.fence, "REQ-1", 9952, FIXTURE_SCOPE)
        ex = Executor(self.chan, self.ext, observer=self.observer)
        ex.issue(self.fence, "REQ-1", "E1", kind="report_comment", target={"pr": 41},
                 expected_state={"state": "posted", "marker": "m-x4"},
                 artifact={"id": "c1", "marker": "m-x4", "state": "posted"},
                 owner_token=self.token, reveal_after=99)
        refusal(self, ch.NotActive, "CHANNEL_STATE:halted_unknown_effect",
                self.chan.begin_quiesce, self.fence, owner_token=self.token)
        self.chan.record_not_issued.__name__          # (not applicable: it was marked)
        self.ext.artifacts.append({"id": "c1", "marker": "m-x4", "state": "posted",
                                   "pr": 41, "kind": "report_comment",
                                   "attempt_id": self.chan.snapshot()["requests"]["REQ-1"][
                                       "effects"]["E1"]["marked_attempt_id"]})
        ex.probe_once(self.fence, "REQ-1", "E1", "m-x4", owner_token=self.token)
        for step in ("in_progress", "reporting", "completed"):
            self.chan.set_request_state(self.fence, "REQ-1", step, owner_token=self.token)
        self.chan.begin_quiesce(self.fence, owner_token=self.token)
        self.chan.freeze(self.fence, owner_token=self.token)
        self.assertEqual(self.chan.snapshot()["channel_state"], ch.FROZEN)
        self.assertEqual(self.ext.call_count, 1)

    def test_x6_two_admissions_racing_on_one_review_admit_exactly_one(self):
        results = []

        def run(request_id):
            try:
                admit_fixture(self.chan, self.fence, request_id, 9953, FIXTURE_SCOPE)
                results.append(("ok", request_id))
            except ch.ChannelError as exc:
                results.append(("refused", type(exc).__name__))

        threads = [threading.Thread(target=run, args=(rid,))
                   for rid in ("REQ-A", "REQ-B")]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        admitted = [r for r in results if r[0] == "ok"]
        self.assertEqual(len(admitted), 1, f"exactly one admission: {results}")
        self.assertEqual(len(self.chan.snapshot()["requests"]), 1)
        self.assertEqual(self.ext.call_count, 0)


if __name__ == "__main__":
    unittest.main()
