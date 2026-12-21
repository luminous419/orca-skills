"""Inspection labels only; no admission, authority or execution interfaces."""
import re
from .model import CandidateLabel, Revision, strict_json, InputError

_ID = r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,199}"
_REPORT = re.compile(r"^(?:#{1,6} )?(?:REPORT_ONLY / (" + _ID +
                     r")|\*\*REPORT_ONLY / (" + _ID + r")\*\*)$")
_REPORT_LIKE = re.compile(r"^(?:#{1,6} )?\**REPORT_ONLY(?:[ \t]|$)")
_REQUEST = re.compile(r"^(?:REQUEST_ID:[ \t]*(" + _ID +
                      r")|\*\*REQUEST_ID:[ \t]*(" + _ID + r")\*\*)$")
_DECLARATION = re.compile(r"^ {0,3}(?:#{1,6} )?\**REQUEST_ID:")
_FENCE = re.compile(r"^ {0,3}(\x60{3,}|~{3,})")
_UNSUPPORTED_BREAK = re.compile(r"[\r\v\f\x1c-\x1e\x85\u2028\u2029]")


def _lines(body):
    raw = body.split("\n")
    return tuple(line[:-1] if i < len(raw) - 1 and line.endswith("\r") else line
                 for i, line in enumerate(raw))


def _indented_code(line):
    return line.startswith("    ") or bool(re.match(r"^ {0,3}\t", line))


def _visible_lines(lines):
    """A conservative exclusion scanner, not a Markdown rendering parser."""
    fence = None
    quoted_or_indented = False
    visible = []
    for line in lines:
        if fence is not None:
            closing = r" {0,3}" + re.escape(fence[0]) + "{" + str(fence[1]) + r",}[ \t]*"
            if re.fullmatch(closing, line):
                fence = None
            continue
        if not line.strip(" \t"):
            quoted_or_indented = False
            continue
        if quoted_or_indented:
            continue
        if re.match(r"^ {0,3}>", line) or _indented_code(line):
            quoted_or_indented = True
            continue
        opening = _FENCE.match(line)
        if opening:
            marker = opening.group(1)
            fence = (marker[0], len(marker))
            continue
        visible.append(line)
    return tuple(visible)


def classify(snapshot):
    if type(snapshot) is not tuple or any(type(r) is not Revision for r in snapshot):
        raise InputError("INVALID_SNAPSHOT")
    rows = []
    by_id = {}
    by_event = {}
    for r in snapshot:
        content = strict_json(r.canonical_content)
        lines = _lines(content["body"])
        first_raw = next((line for line in lines if line.strip(" \t")), "")
        first = "" if _indented_code(first_raw) else first_raw.strip(" \t")
        if _REPORT.fullmatch(first):
            rows.append((r, "REPORT_ONLY", ()))
            continue
        ambiguous = bool(_REPORT_LIKE.match(first)) or any(
            _UNSUPPORTED_BREAK.search(line) for line in lines)
        visible = _visible_lines(lines)
        matches = tuple(_REQUEST.fullmatch(line) for line in visible)
        ids = tuple(sorted({match.group(1) or match.group(2) for match in matches if match}))
        declaration_count = sum(bool(_DECLARATION.match(line)) for line in visible)
        label = "UNCLASSIFIED"
        if len(ids) == 1 and declaration_count == 1 and content["kind"] == "review" and not ambiguous:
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
