"""Closed synthetic observation schema. Digests provide no authentication."""
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
import hashlib
import json
import re

BODY_LIMIT = 64 * 1024
FRAME_LIMIT = 128 * 1024
LEDGER_LIMIT = 8 * 1024 * 1024
REVISION_LIMIT = 10_000
CONTENT_DOMAIN = b"A0-CONTENT-v1\0"
FRAME_DOMAIN = b"A0-FRAME-v1\0"
KINDS = ("issue_comment", "review", "review_comment")
CONTENT_FIELDS = frozenset(("repository", "pr_number", "kind", "original_numeric_id",
    "body", "author", "source_state", "source_commit", "source_revision",
    "parent_review_id", "path", "line"))
META_FIELDS = frozenset(("observed_at", "delivery_id", "complete", "body_length",
    "queried_pr_head"))


class A0Error(Exception):
    def __init__(self, code, *, offset=None):
        self.code = code
        self.offset = offset
        super().__init__(code)


class InputError(A0Error):
    pass


class StorageError(A0Error):
    pass


class CheckpointError(StorageError):
    pass


class WriterBusy(StorageError):
    pass


class InjectedFault(StorageError):
    pass


class Failpoint(Enum):
    NONE = 0
    BEFORE_WRITE = 1
    AFTER_PARTIAL_WRITE = 2
    AFTER_FRAME_WRITE = 3
    FSYNC_ERROR = 4
    AFTER_FSYNC = 5


@dataclass(frozen=True)
class Checkpoint:
    ledger_id: str
    last_seq: int
    last_frame_digest: str


@dataclass(frozen=True)
class Revision:
    seq: int
    event_key: tuple
    canonical_content: bytes
    content_digest: str
    observed_at: str
    delivery_id: str
    queried_pr_head: str | None
    predecessor_seq: int | None


@dataclass(frozen=True)
class Observation:
    status: str
    revision: Revision
    checkpoint: Checkpoint
    diagnostics: tuple = ()


@dataclass(frozen=True)
class Inspection:
    status: str
    reason: str | None
    offset: int | None
    record_count: int | None


@dataclass(frozen=True)
class CandidateLabel:
    event_key: tuple
    content_digest: str
    label: str
    request_ids: tuple
    conflicts: tuple


@dataclass(frozen=True)
class ValidatedEvent:
    event_key: tuple
    canonical_content: bytes
    content_digest: str
    observed_at: str
    delivery_id: str
    queried_pr_head: str | None


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def digest(domain, data):
    return hashlib.sha256(domain + data).hexdigest()


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise InputError("DUPLICATE_JSON_KEY")
        result[key] = value
    return result


def _constant(value):
    raise InputError("INVALID_JSON_CONSTANT")


def strict_json(raw):
    try:
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise InputError("INVALID_JSON") from exc


def _string(value, limit, code):
    if type(value) is not str:
        raise InputError(code)
    try:
        size = len(value.encode("utf-8"))
    except UnicodeError as exc:
        raise InputError("INVALID_UTF8") from exc
    if size > limit:
        raise InputError("LIMIT_EXCEEDED")
    return value


def _positive(value):
    if type(value) is not int or not 1 <= value <= 2**63 - 1:
        raise InputError("INVALID_ID")


def _commit(value, nullable):
    if value is None and nullable:
        return None
    if type(value) is not str or not re.fullmatch(r"[0-9a-fA-F]{40}", value):
        raise InputError("INVALID_COMMIT")
    return value.lower()


def ledger_identity(value):
    if type(value) is not str or not re.fullmatch(r"[0-9a-f]{32}", value):
        raise InputError("INVALID_LEDGER_ID")
    return value


def validate_checkpoint(value):
    if type(value) is not Checkpoint:
        raise CheckpointError("CHECKPOINT_REQUIRED")
    try:
        ledger_identity(value.ledger_id)
    except InputError as exc:
        raise CheckpointError("INVALID_CHECKPOINT") from exc
    if (type(value.last_seq) is not int or not 0 <= value.last_seq <= REVISION_LIMIT
            or type(value.last_frame_digest) is not str
            or not re.fullmatch(r"[0-9a-f]{64}", value.last_frame_digest)):
        raise CheckpointError("INVALID_CHECKPOINT")


def validate_event(value):
    if type(value) is not dict or set(value) != CONTENT_FIELDS | META_FIELDS:
        raise InputError("INVALID_FIELDS")
    v = value.copy()
    repo = _string(v["repository"], 201, "INVALID_REPOSITORY")
    if not re.fullmatch(r"[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+", repo) or repo.split("/")[1] in (".", ".."):
        raise InputError("INVALID_REPOSITORY")
    v["repository"] = repo.lower()
    _positive(v["pr_number"])
    _positive(v["original_numeric_id"])
    if type(v["kind"]) is not str or v["kind"] not in KINDS:
        raise InputError("INVALID_KIND")
    body = _string(v["body"], BODY_LIMIT, "BODY_REQUIRED")
    if type(v["complete"]) is not bool or not v["complete"]:
        raise InputError("INCOMPLETE_INPUT")
    if type(v["body_length"]) is not int or v["body_length"] != len(body.encode("utf-8")):
        raise InputError("BODY_LENGTH_MISMATCH")
    if v["author"] is not None:
        author = _string(v["author"], 100, "INVALID_AUTHOR")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", author):
            raise InputError("INVALID_AUTHOR")
    states = ("COMMENTED", "APPROVED", "CHANGES_REQUESTED", "DISMISSED") if v["kind"] == "review" else ("COMMENT",)
    if v["source_state"] is not None and (type(v["source_state"]) is not str or v["source_state"] not in states):
        raise InputError("UNKNOWN_SOURCE_STATE")
    v["source_commit"] = _commit(v["source_commit"], v["kind"] == "issue_comment")
    if v["source_revision"] is not None:
        _string(v["source_revision"], 256, "INVALID_SOURCE_REVISION")
    if v["kind"] == "review_comment":
        _positive(v["parent_review_id"])
        path = _string(v["path"], 1024, "INVALID_INLINE_PATH")
        if not path or "\0" in path:
            raise InputError("INVALID_INLINE_PATH")
        if v["line"] is not None:
            _positive(v["line"])
    elif any(v[name] is not None for name in ("parent_review_id", "path", "line")):
        raise InputError("UNEXPECTED_INLINE_FIELDS")
    observed = _string(v["observed_at"], 40, "INVALID_OBSERVED_AT")
    if not re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d{1,6})?(?:Z|[+-]\d\d:\d\d)", observed):
        raise InputError("INVALID_OBSERVED_AT")
    try:
        parsed = datetime.fromisoformat(observed.replace("Z", "+00:00"))
        observed = parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    except (ValueError, OverflowError) as exc:
        raise InputError("INVALID_OBSERVED_AT") from exc
    delivery = _string(v["delivery_id"], 256, "INVALID_DELIVERY_ID")
    if not delivery:
        raise InputError("INVALID_DELIVERY_ID")
    head = _commit(v["queried_pr_head"], True)
    content = canonical({name: v[name] for name in CONTENT_FIELDS})
    key = tuple(v[name] for name in ("repository", "pr_number", "kind", "original_numeric_id"))
    return ValidatedEvent(key, content, digest(CONTENT_DOMAIN, content), observed, delivery, head)
