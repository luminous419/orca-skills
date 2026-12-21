"""Append-only fixture storage; no automatic repair and no operational integration."""
import errno
import os
import stat
import threading
try:
    import fcntl
except ImportError:
    fcntl = None

from .model import (BODY_LIMIT, FRAME_LIMIT, LEDGER_LIMIT, REVISION_LIMIT,
    FRAME_DOMAIN, Checkpoint, Revision, Observation, Inspection, Failpoint,
    InputError, StorageError, CheckpointError, WriterBusy, InjectedFault,
    canonical, digest, strict_json, ledger_identity, validate_checkpoint,
    validate_event)

_HEADER = frozenset(("version", "kind", "ledger_id", "seq", "prev_digest", "frame_digest"))
_RECORD = frozenset(("version", "kind", "seq", "prev_digest", "content",
    "content_digest", "observed_at", "delivery_id", "queried_pr_head",
    "predecessor_seq", "frame_digest"))
_REGISTRY = set()
_REGISTRY_LOCK = threading.Lock()


def _platform():
    if fcntl is None or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        raise StorageError("UNSUPPORTED_STORAGE")


def _path(path):
    if type(path) is not str or not path.startswith("/") or "\0" in path:
        raise InputError("INVALID_ROOT")
    parts = path.split("/")[1:]
    if not parts or any(p in ("", ".", "..") for p in parts):
        raise InputError("INVALID_ROOT")
    return parts


def _walk(parts):
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise


def _identity(s):
    return (s.st_dev, s.st_ino)


def _regular(fd):
    s = os.fstat(fd)
    if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
        raise StorageError("UNSAFE_FILE")
    return _identity(s)


def _io_error(exc):
    if exc.errno in (errno.ELOOP, errno.ENOTDIR):
        return StorageError("UNSAFE_PATH")
    if exc.errno == errno.ENOENT:
        return StorageError("STORAGE_LOST")
    if exc.errno in (errno.ENOSYS, errno.ENOTSUP, errno.EINVAL):
        return StorageError("UNSUPPORTED_STORAGE")
    return StorageError("STORAGE_IO_ERROR")


def _frame(fields):
    result = dict(fields)
    result["frame_digest"] = digest(FRAME_DOMAIN, canonical(fields))
    return result


def _write_all(fd, raw):
    offset = 0
    while offset < len(raw):
        n = os.write(fd, raw[offset:])
        if n <= 0:
            raise StorageError("SHORT_WRITE")
        offset += n


def _duplicate(same_event, event):
    for revision in same_event:
        if revision.content_digest == event.content_digest:
            if revision.canonical_content != event.canonical_content:
                raise InputError("CONFLICTING_DIGEST")
            diagnostic = (("VARIANT_REOBSERVED_ORDER_UNKNOWN",)
                          if revision.seq != same_event[-1].seq else ())
            return revision, diagnostic
    return None


def _decode(raw):
    if not raw:
        raise StorageError("MISSING_HEADER", offset=0)
    if len(raw) > LEDGER_LIMIT:
        raise StorageError("LIMIT_EXCEEDED", offset=0)
    if not raw.endswith(b"\n"):
        raise StorageError("INCOMPLETE_TAIL", offset=raw.rfind(b"\n") + 1)
    frames = raw.splitlines(keepends=True)
    revisions = []
    previous_digest = None
    latest = {}
    contents = {}
    offset = 0
    ledger_id = None
    for seq, line in enumerate(frames):
        if len(line) > FRAME_LIMIT or seq > REVISION_LIMIT:
            raise StorageError("LIMIT_EXCEEDED", offset=offset)
        try:
            f = strict_json(line)
            if type(f) is not dict or set(f) != (_HEADER if seq == 0 else _RECORD):
                raise InputError("INVALID_FIELDS")
            if type(f["version"]) is not int or f["version"] != 1:
                raise StorageError("UNSUPPORTED_FORMAT", offset=offset)
            if type(f["seq"]) is not int or f["seq"] != seq or f["prev_digest"] != previous_digest:
                raise InputError("INVALID_CHAIN")
            data = {k: v for k, v in f.items() if k != "frame_digest"}
            if f["frame_digest"] != digest(FRAME_DOMAIN, canonical(data)) or canonical(f) + b"\n" != line:
                raise InputError("INVALID_FRAME_DIGEST")
            if seq == 0:
                if f["kind"] != "header":
                    raise InputError("MISSING_HEADER")
                ledger_id = ledger_identity(f["ledger_id"])
            else:
                if f["kind"] != "observation" or type(f["content"]) is not dict:
                    raise InputError("INVALID_RECORD")
                c = f["content"]
                if type(c.get("body")) is not str:
                    raise InputError("INVALID_BODY")
                v = validate_event({**c, "observed_at": f["observed_at"],
                    "delivery_id": f["delivery_id"], "queried_pr_head": f["queried_pr_head"],
                    "complete": True, "body_length": len(c["body"].encode("utf-8"))})
                if (v.canonical_content != canonical(c) or v.content_digest != f["content_digest"]
                        or v.observed_at != f["observed_at"] or v.queried_pr_head != f["queried_pr_head"]):
                    raise InputError("NONCANONICAL_CONTENT")
                identity = (v.event_key, v.content_digest)
                if identity in contents:
                    raise InputError("DUPLICATE_REVISION")
                expected_predecessor = latest.get(v.event_key)
                predecessor = f["predecessor_seq"]
                if (predecessor is not None and type(predecessor) is not int) or predecessor != expected_predecessor:
                    raise InputError("INVALID_PREDECESSOR")
                contents[identity] = v.canonical_content
                latest[v.event_key] = seq
                revisions.append(Revision(seq, v.event_key, v.canonical_content,
                    v.content_digest, v.observed_at, v.delivery_id, v.queried_pr_head, predecessor))
            previous_digest = f["frame_digest"]
        except (InputError, ValueError, UnicodeError, TypeError, KeyError, RecursionError) as exc:
            raise StorageError("CORRUPT_STORAGE", offset=offset) from exc
        offset += len(line)
    return tuple(revisions), Checkpoint(ledger_id, len(frames) - 1, previous_digest)


class _Handle:
    def __init__(self, root, root_fd, lock_fd, data_fd, root_id):
        self._root = root
        self._root_fd = root_fd
        self._lock_fd = lock_fd
        self._data_fd = data_fd
        self._root_id = root_id
        self._lock_id = _regular(lock_fd)
        self._data_id = _regular(data_fd)
        self._pid = os.getpid()
        self._state = "OPEN"
        self._operation = threading.Lock()
        self._checkpoint = None

    @property
    def checkpoint(self):
        self._begin()
        try:
            self._read_checked()
            return self._checkpoint
        finally:
            self._operation.release()

    def _begin(self):
        if self._pid != os.getpid():
            raise StorageError("FOREIGN_PROCESS")
        if not self._operation.acquire(blocking=False):
            raise WriterBusy("WRITER_BUSY")
        if self._state != "OPEN":
            self._operation.release()
            raise StorageError(self._state)

    def _check_identity(self):
        fd = _walk(_path(self._root))
        try:
            if _identity(os.fstat(fd)) != self._root_id:
                raise StorageError("STORAGE_REPLACED_OR_LOST")
        finally:
            os.close(fd)
        for name, fd, expected in (("writer.lock", self._lock_fd, self._lock_id),
                                  ("ledger.jsonl", self._data_fd, self._data_id)):
            s = os.stat(name, dir_fd=self._root_fd, follow_symlinks=False)
            if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or _identity(s) != expected or _regular(fd) != expected:
                raise StorageError("STORAGE_REPLACED_OR_LOST")

    def _read(self):
        self._check_identity()
        if os.fstat(self._data_fd).st_size > LEDGER_LIMIT:
            raise StorageError("LIMIT_EXCEEDED")
        os.lseek(self._data_fd, 0, os.SEEK_SET)
        raw = bytearray()
        while len(raw) <= LEDGER_LIMIT:
            part = os.read(self._data_fd, min(65536, LEDGER_LIMIT + 1 - len(raw)))
            if not part:
                break
            raw.extend(part)
        result = _decode(bytes(raw))
        self._check_identity()
        return result

    def _read_checked(self):
        try:
            revisions, checkpoint = self._read()
            if checkpoint != self._checkpoint:
                code = "UNCERTAIN_SUFFIX" if (checkpoint.ledger_id == self._checkpoint.ledger_id
                    and checkpoint.last_seq > self._checkpoint.last_seq) else "CHECKPOINT_MISMATCH"
                raise CheckpointError(code)
            return revisions
        except OSError as exc:
            self._state = "FAULTED"
            raise _io_error(exc) from exc
        except StorageError:
            self._state = "FAULTED"
            raise

    def snapshot(self):
        self._begin()
        try:
            return self._read_checked()
        finally:
            self._operation.release()

    def observe(self, event, *, failpoint=Failpoint.NONE, expected_digest=None):
        v = validate_event(event)
        if type(failpoint) is not Failpoint:
            raise InputError("INVALID_FAILPOINT")
        if expected_digest is not None and (type(expected_digest) is not str or expected_digest != v.content_digest):
            raise InputError("CONFLICTING_DIGEST")
        self._begin()
        try:
            revisions = self._read_checked()
            same_event = [r for r in revisions if r.event_key == v.event_key]
            duplicate = _duplicate(same_event, v)
            if duplicate is not None:
                r, diagnostic = duplicate
                return Observation("DUPLICATE", r, self._checkpoint, diagnostic)
            if len(revisions) >= REVISION_LIMIT:
                raise InputError("LIMIT_EXCEEDED")
            seq = self._checkpoint.last_seq + 1
            predecessor = same_event[-1].seq if same_event else None
            f = _frame({"version": 1, "kind": "observation", "seq": seq,
                "prev_digest": self._checkpoint.last_frame_digest,
                "content": strict_json(v.canonical_content), "content_digest": v.content_digest,
                "observed_at": v.observed_at, "delivery_id": v.delivery_id,
                "queried_pr_head": v.queried_pr_head, "predecessor_seq": predecessor})
            raw = canonical(f) + b"\n"
            if len(raw) > FRAME_LIMIT or os.fstat(self._data_fd).st_size + len(raw) > LEDGER_LIMIT:
                raise InputError("LIMIT_EXCEEDED")
            if failpoint is Failpoint.BEFORE_WRITE:
                raise InjectedFault("BEFORE_WRITE")
            os.lseek(self._data_fd, 0, os.SEEK_END)
            if failpoint is Failpoint.AFTER_PARTIAL_WRITE:
                _write_all(self._data_fd, raw[:len(raw) // 2])
                raise InjectedFault("AFTER_PARTIAL_WRITE")
            _write_all(self._data_fd, raw)
            if failpoint is Failpoint.AFTER_FRAME_WRITE:
                raise InjectedFault("AFTER_FRAME_WRITE")
            if failpoint is Failpoint.FSYNC_ERROR:
                raise OSError(errno.EIO, "synthetic fsync failure")
            os.fsync(self._data_fd)
            if failpoint is Failpoint.AFTER_FSYNC:
                raise InjectedFault("AFTER_FSYNC")
            self._check_identity()
            self._checkpoint = Checkpoint(self._checkpoint.ledger_id, seq, f["frame_digest"])
            r = Revision(seq, v.event_key, v.canonical_content, v.content_digest,
                         v.observed_at, v.delivery_id, v.queried_pr_head, predecessor)
            return Observation("APPENDED", r, self._checkpoint)
        except OSError as exc:
            self._state = "FAULTED"
            raise _io_error(exc) from exc
        except StorageError:
            self._state = "FAULTED"
            raise
        finally:
            self._operation.release()

    def close(self):
        if self._pid != os.getpid():
            raise StorageError("FOREIGN_PROCESS")
        if not self._operation.acquire(blocking=False):
            raise WriterBusy("WRITER_BUSY")
        try:
            if self._state == "CLOSED":
                return
            self._state = "CLOSED"
            first_error = None
            for fd in (self._data_fd, self._lock_fd, self._root_fd):
                try:
                    os.close(fd)
                except OSError as exc:
                    first_error = first_error or exc
            with _REGISTRY_LOCK:
                _REGISTRY.discard(self._root_id)
            if first_error is not None:
                raise _io_error(first_error)
        finally:
            self._operation.release()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.close()


def _open(root, *, readonly=False):
    _platform()
    parts = _path(root)
    fds = []
    registered = None
    try:
        root_fd = _walk(parts)
        fds.append(root_fd)
        root_id = _identity(os.fstat(root_fd))
        with _REGISTRY_LOCK:
            if root_id in _REGISTRY:
                raise WriterBusy("WRITER_BUSY")
            _REGISTRY.add(root_id)
            registered = root_id
        lock_fd = os.open("writer.lock", os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root_fd)
        fds.append(lock_fd)
        _regular(lock_fd)
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            if exc.errno in (errno.EACCES, errno.EAGAIN):
                raise WriterBusy("WRITER_BUSY") from exc
            raise
        flags = os.O_RDONLY if readonly else os.O_RDWR | os.O_APPEND
        data_fd = os.open("ledger.jsonl", flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=root_fd)
        fds.append(data_fd)
        return _Handle(root, root_fd, lock_fd, data_fd, root_id)
    except BaseException as exc:
        for fd in reversed(fds):
            os.close(fd)
        if registered is not None:
            with _REGISTRY_LOCK:
                _REGISTRY.discard(registered)
        if isinstance(exc, OSError):
            raise _io_error(exc) from exc
        raise


def create_new(temp_root, ledger_id):
    _platform()
    parts = _path(temp_root)
    ledger_identity(ledger_id)
    fds = []
    try:
        parent_fd = _walk(parts[:-1])
        fds.append(parent_fd)
        try:
            os.mkdir(parts[-1], mode=0o700, dir_fd=parent_fd)
        except FileExistsError as exc:
            raise StorageError("ROOT_EXISTS") from exc
        root_fd = os.open(parts[-1], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent_fd)
        fds.append(root_fd)
        lock_fd = os.open("writer.lock", os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=root_fd)
        fds.append(lock_fd)
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        data_fd = os.open("ledger.jsonl", os.O_CREAT | os.O_EXCL | os.O_RDWR | os.O_NOFOLLOW, 0o600, dir_fd=root_fd)
        fds.append(data_fd)
        f = _frame({"version": 1, "kind": "header", "ledger_id": ledger_id,
                    "seq": 0, "prev_digest": None})
        _write_all(data_fd, canonical(f) + b"\n")
        os.fsync(data_fd)
        os.fsync(lock_fd)
        os.fsync(root_fd)
        os.fsync(parent_fd)
    except OSError as exc:
        raise _io_error(exc) from exc
    finally:
        for fd in reversed(fds):
            os.close(fd)
    checkpoint = Checkpoint(ledger_id, 0, f["frame_digest"])
    return open_existing(temp_root, checkpoint)


def open_existing(temp_root, expected_checkpoint):
    validate_checkpoint(expected_checkpoint)
    handle = _open(temp_root)
    handle._checkpoint = expected_checkpoint
    try:
        handle.snapshot()
        return handle
    except BaseException:
        handle.close()
        raise


def inspect_existing(temp_root):
    handle = None
    try:
        handle = _open(temp_root, readonly=True)
        revisions, _ = handle._read()
        return Inspection("UNACKNOWLEDGED", None, None, len(revisions))
    except OSError as exc:
        error = _io_error(exc)
        return Inspection("REFUSED", error.code, error.offset, None)
    except StorageError as exc:
        return Inspection("REFUSED", exc.code, exc.offset, None)
    finally:
        if handle is not None:
            handle.close()
