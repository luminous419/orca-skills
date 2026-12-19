# evidence/15-47-8-preview-surface-trace.md — OS-47 item 47-8 surface and call path

run_90b683d9214e, ANALYSIS iteration 2, resolving review finding **F-003** for item 47-8.
Read-only source trace at `main` @ `bd49055`. ANALYSIS iteration 1 said *"no standalone
preview-record-boundary implementation was located"* and nevertheless labelled the item
SAFE DEFERRED. This file establishes the surface and the call path, and the label changes.

47-8's Jira requirement (ORIGINAL_REQUEST §5): *"Preserve structured preview record
boundaries; partial prefix non-classifiable."*

---

## 1. The surface EXISTS and is named

**사실** `screen_preview` is a declared evidence tier:
`EVIDENCE_TIERS = ("bound_structured", "structured_stream", "raw", "screen_preview", "title")`
and `SUPPLEMENTARY_TIERS = frozenset({"screen_preview", "title"})`
(`scripts/deterministic_workflow/standalone_lifecycle.py:80-82`), with the typed observation
shape at `:250`. `:70-71` records that `bound_structured` is *"the ONLY readiness-accepting
tier"*.

## 2. The PRODUCER, and where the partial prefix comes from

**사실** `StandaloneDriver.readiness_evidence`
(`scripts/deterministic_workflow/standalone_drivers.py:696`) builds the observation at
`:733-740`:

```python
observation = {"tier": "screen_preview", "text": text[-2000:], ...}
if raw is not None:
    preview_raw = raw[-2000:]
    observation["raw"] = preview_raw
    observation["start_offset"] = len(raw) - len(preview_raw)
```

**추론** `text[-2000:]` and `raw[-2000:]` cut at an arbitrary position, so a structured record
straddling that position is delivered as a **partial prefix by construction**. This is the
exact input 47-8 is about, and it is produced on a live path.

**사실 — the producer is reached in production**: `standalone_runtime.py:3400` calls
`self.driver.readiness_evidence(...)` inside `StandaloneSession.readiness`, which
`await_ready` (`:3435`) drives on every launch.

## 3. Consumer A — readiness: SAFE, and this is direct structural evidence

**사실** `may_send_prompt` reads `evidence["supplementary"]` for exactly one purpose — to
derive refusals, *"which can only subtract"* (`standalone_lifecycle.py:1017-1019`,
`:1037-1044`) — and then **does not pass it to the decision at all**.

**사실** `decide_readiness` (`:408-413`) **takes no `supplementary` parameter**, and its
docstring states why: *"That omission is the enforcement, not a comment about one: there is no
argument through which a title or a screen reading could reach this decision, so 'a title
accepted readiness' cannot be written — it is a `TypeError`."*

**추론** A truncated preview therefore **cannot** make a run ready, whatever its partial
content. For the readiness direction, 47-8's safety is established **by signature**, not by
inference from an adjacent record family.

## 4. Consumer B — stop permission: NOT REACHABLE by the product today

**사실** `may_stop` (`:1080-1101`) is the one place a preview **grants** permission:
`if known_ready_preview: return {"surface": "S4", "tier": "screen_preview", "may_stop": True}`
(`:1095-1096`).

**사실** `may_stop` has **no production caller**. `grep -rn 'known_ready_preview\|may_stop('`
over `scripts/deterministic_workflow/*.py` excluding tests returns only its own definition
(`:1080`, `:1081`) and its own internal use (`:1095`). It is exposed through
`SURFACE_FUNCTIONS` (`:1105`), and `grep -rn 'SURFACE_FUNCTIONS' scripts/` outside that line
returns **only** `scripts/test_os37_lifecycle.py:257,258,296`.

**추론** The one direction in which a partial preview prefix could grant something is
**unreachable from any shipped call path** at this baseline. That is the direct
"product cannot reach that surface" evidence F-003 allows for a NOT-APPLICABLE label — but it
covers only this sub-path, not the item.

## 5. Consumer C — refusal classification: NOT ESTABLISHED

**사실** `may_send_prompt` passes the preview's raw bytes, offset-translated into the tail's
coordinate space, to `classify_refusals_in_capture(bytes(raw), preview_events)`
(`:1046-1052`), which delegates to `refusal_evidence` (`:915-923`) — a **pattern scan over raw
bytes**, not a structured-record parse. `classify_refusals` (`:926-960`) scans the text it is
given both as-is and with terminal control sequences stripped, where *"the stripped view can
only ADD a match, never remove one"* (`:941-947`).

**미검증 — the decisive question for 47-8 is here and is NOT answered.** Whether a structured
record cut by the 2000-unit truncation is treated as **non-classifiable**, or whether a pattern
straddling the cut can cause a refusal to fire or fail to fire, was **not traced**. The scan
reads bytes rather than records, so there is no record-boundary check to point at — which is
itself consistent with 47-8 describing a missing behaviour, but this Worker did **not**
establish that, and will not infer it.

## 6. Classification

| sub-path | status | evidence |
|---|---|---|
| readiness acceptance from a preview | **cannot happen** | `decide_readiness` has no `supplementary` parameter (`:408-413`) |
| stop permission from a preview | **not reachable in production** | `may_stop` has no production caller (§4) |
| refusal classification over a truncated preview | **UNVERIFIED** | §5 |

**추론 — therefore 47-8 is RELEASE-BLOCKING UNVERIFIED, not SAFE DEFERRED and not NOT
APPLICABLE.** Two of its three sub-paths are provably safe or provably unreachable, which is
real progress over iteration 1's "no implementation located"; but the third is live, is the one
the Jira text actually describes, and is untraced. ORIGINAL_REQUEST ER-008 permits a
preview deferral only when **demonstrably** safe, and AC-16 requires actual supported-surface
and call-path evidence. One untraced live sub-path is not a demonstration.
