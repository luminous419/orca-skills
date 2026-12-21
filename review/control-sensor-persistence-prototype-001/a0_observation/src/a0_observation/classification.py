"""Inspection labels only; no admission, authority or execution interfaces."""
import re
from .model import CandidateLabel, Revision, strict_json, InputError

_ID = r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}"
_REPORT = re.compile(r"^(?:#{1,6} )?REPORT_ONLY / (" + _ID + r")$")
_REQUEST = re.compile(r"^\*{0,2}REQUEST_ID:\s*(" + _ID + r")\*{0,2}$", re.MULTILINE)


def classify(snapshot):
    if type(snapshot) is not tuple or any(type(r) is not Revision for r in snapshot):
        raise InputError("INVALID_SNAPSHOT")
    rows = []
    by_id = {}
    by_event = {}
    for r in snapshot:
        content = strict_json(r.canonical_content)
        body = content["body"]
        first = next((line.strip() for line in body.splitlines() if line.strip()), "")
        if _REPORT.fullmatch(first):
            rows.append((r, "REPORT_ONLY", ()))
            continue
        ids = tuple(sorted(set(_REQUEST.findall(body))))
        declaration_count = len(re.findall(r"^\*{0,2}REQUEST_ID:", body, re.MULTILINE))
        label = "UNCLASSIFIED"
        if len(ids) == 1 and declaration_count == 1 and content["kind"] == "review":
            label = "REQUEST_CANDIDATE_METADATA"
        elif declaration_count > 1:
            label = "CONFLICT"
        for request_id in ids:
            by_id.setdefault(request_id, set()).add(r.event_key)
        by_event.setdefault(r.event_key, set()).update(ids)
        rows.append((r, label, ids))
    result = []
    for r, label, ids in rows:
        conflicts = []
        if label != "REPORT_ONLY":
            if any(len(by_id[x]) > 1 for x in ids):
                conflicts.append("REQUEST_ID_MULTIPLE_EVENTS")
            if len(by_event.get(r.event_key, ())) > 1:
                conflicts.append("EVENT_MULTIPLE_REQUEST_IDS")
            if label == "CONFLICT":
                conflicts.append("MULTIPLE_DECLARATIONS")
        result.append(CandidateLabel(r.event_key, r.content_digest,
            "CONFLICT" if conflicts else label, ids, tuple(conflicts)))
    return tuple(result)
