"""Shared fixtures: isolated storage under the prototype's own work/ dir, manual clock.

Candidate 003 (R-01): admission now needs a minted approval grant, so the fixture below
builds one THROUGH THE REAL CHAIN -- trust anchor, `authorize`, `grant_for` -- instead of
handing the channel a scope dictionary.  The fixture therefore cannot weaken any invariant
it is meant to exercise: every check a production admission would face is still run.
"""
import shutil
import tempfile
from pathlib import Path

import channel as ch
from store import DurableDocument, Hooks

WORK_ROOT = Path(__file__).resolve().parent.parent / "work"
# Candidate 002: the fixture scope now states its capability explicitly, because the
# corrected channel binds operations and targets into the ledger (finding P-01).  The type is
# the fixture-only `PROTOTYPE_FIXTURE`, which is what lets the existing suite drive both a
# comment effect and a merge-shaped effect; no protocol type gained any capability.
MAIN_SHA = "7be8828cc697d5dc702cd30488dd3df2489f24a4"

# The counterexample modules are run against BOTH the prior candidate and this one, so the
# fixture detects which tree it is bound to.  On this tree it always takes the strict path --
# a real grant through the real approval chain -- so it cannot weaken anything it is meant to
# exercise; on the older tree it falls back to that tree's own admission call, which is
# exactly what the counterexamples are there to expose.
_STRICT_TREE = hasattr(ch, "mint_grant")
# Candidate 004 (R-01): the canonical authorization carries every authoritative field, with
# the approval BASELINE separated from the TARGET HEAD.  The fixture declares both, and the
# anchor -- never the caller -- is the source of all of them.
_CANONICAL_TREE = hasattr(ch, "canonical_binding")
# The head the fixture approval pins for its state-changing operation.  It is a
# SEPARATE field from the baseline: the new counterexamples move one and not the other.
TARGET_HEAD_SHA = MAIN_SHA
OTHER_HEAD_SHA = "5f48a7ee50fe41cb79f5c85379607b9b3f2dbe47"
PREDECESSOR_EVENT = "luminous419/orca-skills#41:issue_comment:7887708648"
OBSERVER_ID = "trusted_observer_1"
OBSERVER_SECRET = "fixture-observer-token"
SCOPE = {"type": "PROTOTYPE_FIXTURE", "sha": MAIN_SHA,
         "expected_main_sha": MAIN_SHA, "stop_after_report": True,
         "allowed_operations": ["report_comment", "pr_merge"],
         "allowed_targets": [{"pr": 41}, {"pr": 42}]}
# A standing scope delegation: the risk classes the user pre-approved for the active work.
DELEGATION = {"policy_version": "ORCA-BOUNDED-AUTOAPPROVAL-V1",
              "active_work": "sensor-persistence",
              "auto_risk_classes": ["LOW", "MEDIUM"]}
_NONCE = [0]


def next_nonce(prefix: str = "n") -> str:
    _NONCE[0] += 1
    return f"{prefix}-{_NONCE[0]}"


def anchor_record(request_id, review_id, scope=None, **over):
    """The canonical approval record a trust anchor would hold (fixture)."""
    scope = dict(scope or SCOPE)
    record = {
        "request_id": str(request_id),
        "source_review_id": int(review_id),
        "predecessor_event_key": PREDECESSOR_EVENT,
        "type": scope["type"],
        "repo": "luminous419/orca-skills",
        "control_pr": 41,
        "work_pr": 43,
        "allowed_operations": list(scope.get("allowed_operations")
                                   or sorted(ch.TYPE_OPERATIONS[scope["type"]])),
        "allowed_targets": [dict(t) for t in (scope.get("allowed_targets")
                                              or [{"pr": 41}])],
        "preconditions": {},
        "risk_class": "MEDIUM",
        "approval_baseline_sha": scope.get("expected_main_sha", MAIN_SHA),
        "target_head_sha": TARGET_HEAD_SHA,
        "stop_after_report": True,
        "expires_at": 4_000_000_000.0,   # far future: valid under both the manual and the real clock
        "nonce": next_nonce(str(request_id)),
    }
    record.update(over)
    return record


def trusted_observer(chan, *, observer_id=OBSERVER_ID, secret=OBSERVER_SECRET):
    """Register the channel's independently trusted observation source (fixture)."""
    chan.trust_observer(observer_id, secret)


def attested(marker, found, *, complete=True, observer_id=OBSERVER_ID,
             secret=OBSERVER_SECRET, observed_at=1, cursor=None, **extra):
    """Build an attested observation exactly as a trusted observer would emit one."""
    observation = {"observer_id": observer_id, "marker": marker,
                   "found": [dict(a) for a in found], "complete": bool(complete),
                   "cursor": cursor if cursor is not None else (
                       "END" if complete else "TRUNCATED"),
                   "observed_at": observed_at}
    observation["attestation"] = ch.attestation_for(observation, secret)
    result = {"observation": observation}
    result.update(extra)
    return result


def observe_found(ext, marker):
    """The artifacts the fake external currently holds for a marker."""
    return [dict(a) for a in ext.artifacts if a.get("marker") == marker]


def _new_root(case) -> Path:
    WORK_ROOT.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="chan-", dir=WORK_ROOT))
    case.addCleanup(shutil.rmtree, root, ignore_errors=True)
    return root


def fresh_channel(case, *, root=None, reuse=False, hooks=None, lease_seconds=60.0,
                  boot_at=0.0, clock=None):
    """reuse=True models a restart against the SAME storage with a new process object."""
    created = root is None
    if created:
        root = _new_root(case)
    doc = DurableDocument(Path(root), hooks=hooks or Hooks(full_fsync=True), clock=clock)
    kw = {"clock": clock or ch.ManualClock(), "lease_seconds": lease_seconds,
          "boot_at": boot_at}
    if _STRICT_TREE:
        kw["expected_main_sha"] = MAIN_SHA
    chan = ch.Channel(doc, **kw)
    if reuse:
        return chan
    chan.initialize("luminous419/orca-skills", 41)
    return chan, Path(root)


_MISSING = object()


def authorization(chan, request_id, review_id, scope=None, record_over=None,
                  revoked=None, delegation=_MISSING, with_anchor=False):
    """Run the real approval chain: trust anchor -> authorize()."""
    import authority as auth_mod
    scope = dict(scope or SCOPE)
    req_type = scope["type"]
    if _CANONICAL_TREE:
        record = anchor_record(request_id, review_id, scope, **(record_over or {}))
        anchor = auth_mod.TrustAnchor(
            {request_id: record}, revoked=revoked,
            delegation=DELEGATION if delegation is _MISSING else delegation)
    else:
        anchor = auth_mod.TrustAnchor({request_id: {
            "source_review_id": int(review_id), "type": req_type,
            "allowed_operations": scope.get("allowed_operations")
            or sorted(ch.TYPE_OPERATIONS[req_type]),
            "allowed_targets": scope.get("allowed_targets"),
        }})
    candidate = {"request_id": request_id, "source_review_id": int(review_id),
                 "type": req_type, "author_login": auth_mod.APPROVED_AUTHOR,
                 "scope": {**scope, "expected_main_sha": scope.get("expected_main_sha",
                                                                   MAIN_SHA),
                           "stop_after_report": True}}
    auth = auth_mod.authorize(candidate, expected_main_sha=MAIN_SHA, trust_anchor=anchor)
    return (auth, anchor) if with_anchor else auth


def install_records(chan, records):
    """Install the channel's trusted record source (IR-001).

    The source is INDEPENDENT of whatever object the caller is holding: admission resolves
    the authoritative record from here and compares the presented binding against it, so a
    caller that edits its own copy -- digest included -- no longer matches.
    """
    if hasattr(chan, "register_record_source"):
        store = dict(records)
        chan.register_record_source(lambda rid: store.get(str(rid)))
    return chan


def grant(chan, request_id, review_id, scope=None, **kw):
    """Mint a real admission grant: trust anchor -> authorize() -> grant_for().

    The same canonical record is also installed as the channel's trusted record source, so
    the two sides are independent copies of one approval rather than one mutable object.
    """
    import authority as auth_mod
    auth, anchor = authorization(chan, request_id, review_id, scope, with_anchor=True, **kw)
    if _CANONICAL_TREE and hasattr(chan, "register_record_source"):
        chan.register_record_source(anchor.as_record_source())
    return auth_mod.grant_for(chan, auth)


def admit(chan, fence, request_id, review_id, scope=None, *, record_over=None,
          revoked=None, **kw):
    """Fixture admission through the full approval chain (R-01)."""
    if _STRICT_TREE:
        kw.setdefault("owner_token", getattr(chan, "held_token", None))
        return chan.admit(fence, request_id, int(review_id),
                          grant=grant(chan, request_id, review_id, scope,
                                      record_over=record_over, revoked=revoked),
                          scope=dict(scope or SCOPE), **kw)
    return chan.admit(fence, request_id, int(review_id),
                      scope=dict(scope or SCOPE), **kw)


def recovery_record(doc, decision="accept_current_state", **over):
    """A complete human reconciliation record for whatever gate is currently armed.

    For a SAFETY transition the record cites the exact generation, fence, document digest
    and channel state the marker names, because accepting "the state that survived" is
    precisely what R-03 forbids there.
    """
    marker = doc.pending_marker() or {}
    if decision == "verified_outcome":
        evidence = {"generation": marker.get("target_generation"),
                    "fence": marker.get("fence"),
                    "marker_digest": marker.get("marker_digest"),
                    "observed_channel_state": marker.get("channel_state")}
    else:
        evidence = "offline prototype test"
    record = {"decided_by": "user (control channel review)",
              "decision": decision, "evidence": evidence}
    record.update(over)
    return record


def clear_gate(chan, decision=None, authenticated_by="user (terminal session)", **over):
    """Clear an interruption gate with an authenticated, complete record.

    An ordinary interrupted write may be accepted as it stands; an unfulfilled SAFETY
    transition may not, so the default decision differs by marker kind.
    """
    doc = getattr(chan, "doc", chan)
    marker = doc.pending_marker()
    if marker is None:
        return None
    if decision is None:
        # IR-003: a safety gate is cleared conservatively by default.  "verified_outcome" is
        # only available when the marked write is actually the document on disk, which a halt
        # that failed BEFORE its first replace can never satisfy.
        decision = ("accept_and_remain_halted" if marker.get("safety_transition")
                    else "accept_current_state")
    record = recovery_record(doc, decision, **over)
    if _CANONICAL_TREE:
        return doc.reconcile_pending(reconciliation=record,
                                     authenticated_by=authenticated_by)
    return doc.reconcile_pending(reconciliation={
        "decided_by": record["decided_by"], "decision": "accept_current_state",
        "evidence": "offline prototype test"})


def reissue(chan, request_id, effect_id, canonical_key, ordinal, *, nonce=None,
            expires_at=4_000_000_000.0, install=True, install_key=None):
    """An attempt-specific reissue authorization (IR-006).

    A terminal failure is not permission for another attempt: a fresh one needs its own
    record, naming this request, this canonical effect identity and the attempt ordinal, with
    an unused nonce.  The record is installed on the channel's trusted record source under the
    reissue key, so the ledger resolves it independently of the caller's copy.
    """
    record = {"request_id": str(request_id), "canonical_key": canonical_key,
              "attempt_ordinal": int(ordinal),
              "nonce": nonce or next_nonce(f"reissue-{request_id}-{effect_id}"),
              "expires_at": expires_at}
    if install and hasattr(chan, "register_record_source"):
        existing = chan.record_source
        key = install_key or f"{request_id}#reissue:{int(ordinal)}"

        def source(rid, _existing=existing, _key=key, _record=dict(record)):
            if str(rid) == _key:
                return dict(_record)
            return _existing(rid) if _existing is not None else None
        chan.register_record_source(source)
    return record


def canonical_key_of(chan, request_id, effect_id):
    eff = chan.snapshot()["requests"][request_id]["effects"][effect_id]
    return eff["canonical_key"]
