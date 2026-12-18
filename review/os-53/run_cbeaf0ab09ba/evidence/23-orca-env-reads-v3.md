# evidence/23-orca-env-reads-v3.md — the COMPLETE `ORCA_*` environment-read measurement

**Supersedes `22-orca-env-reads-v2.md`**, which reported **11 reads / 6 names** and was wrong. Review finding
**F-001 (iteration 2)** identified three production reads the v1 sweep structurally could not see. They are
confirmed at HEAD `bd49055` and are now counted. **The corrected figure is 14 reads / 9 names.**

Tool: `evidence/env_reads_v2.py` — stdlib-only, AST-based, executes none of the analysed code.
Scope (unchanged, so the figures are comparable): `scripts/*.py` + `scripts/deterministic_workflow/*.py`,
excluding `test_*`, `os37_r10_*`, `os48_*`, `orca_fake_agent.py`, `fake_*`.

## 0. What v1 missed, and why

| site | shape v1 could not resolve | name |
|---|---|---|
| `scripts/deterministic_workflow/turn_boundary.py:1077` | **conditional owner** — `(env if env is not None else os.environ).get(STOP_HOOK_CAP_ENV)`; v1 required the call owner to be *directly* `os.environ` | `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` (`:1049`) |
| `scripts/deterministic_workflow/turn_boundary.py:1345` | **conditional owner**, same shape | `ORCA_QUIESCENCE_RUN_ID` (`:1035`) |
| `scripts/orca_runtime_harness.py:7241` | **class-attribute key** — `os.environ.get(self.LIVENESS_ENV, "1")`; v1 resolved only *module-level* `NAME = "ORCA_…"` bindings | `ORCA_OS43_COORDINATOR_LIVENESS` (`:7228`) |

v2 widens both axes: an owner is accepted when **any node in its subtree** is an `…environ` attribute or a
bare `environ` name, and a key is resolved from a module-level, **class-level** or function-local
`NAME = "<str>"` binding reached as a bare name or as `self.NAME` / `cls.NAME` / `Class.NAME`. It also accepts
`.pop`, `.setdefault`, subscripts and `os.getenv`.

## 1. The two structural changes that matter more than the count

v2 does two things v1 did not, and they are the reason this figure can be audited rather than trusted.

* **It reports what it cannot resolve.** An environ read whose key does not reduce to a literal is emitted in
  section B below instead of being silently dropped. v1's defect was not only that it missed three shapes —
  it was that a miss was *invisible*.
* **It cross-checks itself textually.** Section C re-scans the same files for every line mentioning
  `environ` / `getenv` and lists any line the AST pass did not account for. That is how a *future* missed
  binding shape becomes visible, including the one blind spot v2 still has by construction (an environ alias
  bound to a variable and keyed at a different site).

**The tool classifies nothing in sections B and C.** It lists them; §2 below dispositions every one of them by
hand. That division is deliberate: a tool that judged its own leftovers would reproduce the defect this file
exists to correct.

---

## A. Production reads whose key resolves to an `ORCA_*` name

| path:line | ORCA_* name | key binding |
| --- | --- | --- |
| `scripts/ci_lane.py:481` | `ORCA_CI_LANGGRAPH_LANE` | via module const LANE_ENV |
| `scripts/decision_contract.py:147` | `ORCA_SKILL_DIR` | via module const SKILL_DIR_ENV |
| `scripts/deterministic_workflow/launcher.py:92` | `ORCA_OS40_RUNTIME_STATE_DIR` | via module const RUNTIME_STATE_DIR_ENV |
| `scripts/deterministic_workflow/launcher.py:107` | `ORCA_OS40_CHECKPOINT_DIR` | via module const CHECKPOINT_DIR_ENV |
| `scripts/deterministic_workflow/turn_boundary.py:229` | `ORCA_CLI_COMMAND` | via module const ORCA_COMMAND_ENV |
| `scripts/deterministic_workflow/turn_boundary.py:1077` | `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | via module const STOP_HOOK_CAP_ENV |
| `scripts/deterministic_workflow/turn_boundary.py:1345` | `ORCA_QUIESCENCE_RUN_ID` | via module const STOP_HOOK_RUN_ENV |
| `scripts/orca_runtime_harness.py:2217` | `ORCA_CLI_COMMAND` | literal |
| `scripts/orca_runtime_harness.py:2718` | `ORCA_TERMINAL_HANDLE` | via module const SELF_HANDLE_ENV |
| `scripts/orca_runtime_harness.py:5935` | `ORCA_TERMINAL_HANDLE` | via module const SELF_HANDLE_ENV |
| `scripts/orca_runtime_harness.py:7241` | `ORCA_OS43_COORDINATOR_LIVENESS` | via class attr LIVENESS_ENV |
| `scripts/orca_runtime_harness.py:8946` | `ORCA_TERMINAL_HANDLE` | via module const SELF_HANDLE_ENV |
| `scripts/orca_runtime_harness.py:9649` | `ORCA_TERMINAL_HANDLE` | via module const SELF_HANDLE_ENV |
| `scripts/run_logging.py:1531` | `ORCA_CLI_COMMAND` | literal |

**14 reads, 9 distinct names.**

names: `ORCA_CI_LANGGRAPH_LANE`, `ORCA_CLI_COMMAND`, `ORCA_OS40_CHECKPOINT_DIR`, `ORCA_OS40_RUNTIME_STATE_DIR`, `ORCA_OS43_COORDINATOR_LIVENESS`, `ORCA_QUIESCENCE_RUN_ID`, `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP`, `ORCA_SKILL_DIR`, `ORCA_TERMINAL_HANDLE`

## B. environ reads whose key this tool could NOT resolve (reported, not dropped)

| path:line | key shape |
| --- | --- |
| `scripts/deterministic_workflow/standalone_env.py:164` | unresolved Name reference |

1 unresolved. Each was inspected by hand; see the note below.

## C. Cross-check: lines mentioning `environ`/`getenv` the AST pass did not account for

| path:line | source |
| --- | --- |
| `scripts/deterministic_workflow/standalone_env.py:3` | `The distinction matters more than it looks.  ``dict(os.environ)`` followed by ``del`` for` |
| `scripts/deterministic_workflow/standalone_env.py:178` | `"""CONSTRUCT the child environment.  ``os.environ`` is never copied.` |
| `scripts/deterministic_workflow/standalone_env.py:185` | `parent = dict(os.environ if parent_env is None else parent_env)` |
| `scripts/deterministic_workflow/turn_boundary.py:1917` | `environ = env if env is not None else os.environ` |
| `scripts/deterministic_workflow/turn_boundary.py:1930` | `else stop_hook_block_cap(environ)` |
| `scripts/deterministic_workflow/turn_boundary.py:1935` | `env=environ,` |
| `scripts/deterministic_workflow/turn_boundary.py:1940` | `unbound_session_decision(payload, artifact_base=base, cap=cap, env=environ),` |
| `scripts/deterministic_workflow/turn_boundary.py:2051` | `environ = env if env is not None else os.environ` |
| `scripts/deterministic_workflow/turn_boundary.py:2052` | `session = (getattr(args, "session_id", "") or "").strip() or current_session_id(environ)` |
| `scripts/review_isolation.py:1017` | `agent_path: Sequence[str] = (), environ: Mapping[str, str] | None = None` |
| `scripts/review_isolation.py:1045` | `env = os.environ if environ is None else environ` |
| `scripts/review_isolation.py:2197` | `def developer_dir_candidates(environ: Mapping[str, str] | None = None) -> tuple[str, ...]:` |
| `scripts/review_isolation.py:2209` | `environ = os.environ if environ is None else environ` |

13 such lines. This tool does NOT classify them -- each one is dispositioned by hand in the accompanying evidence file. They are the places a future missed binding shape would surface.

---

## 2. Hand audit — all 1 section-B entry and all 13 section-C lines, none assumed benign

**B-1 / C-3 — `standalone_env.py:164`, `os.environ.get(reference, "")`.** The key is a **loop variable** over
`profile.auth_secret_ref.items()` — blind spot 2. It cannot be an `ORCA_*` name:
`standalone_profile.py:115-119` closes the declarable credential names to
`{ANTHROPIC_API_KEY, CLAUDE_CODE_OAUTH_TOKEN, OPENAI_API_KEY}` and `:125` closes the config roots to
`{CODEX_HOME}`; a profile declaring any other name is refused at construction. **Not an `ORCA_*` read.**

**C-1, C-2 — `standalone_env.py:3`, `:178`.** Docstring prose quoting ``os.environ``. Not code.

**C-3 — `standalone_env.py:185`, `parent = dict(os.environ if parent_env is None else parent_env)`.** A
whole-environment **copy**, not a keyed read, so the AST pass correctly did not count it — but `parent` is an
environ alias, so its keyed reads were traced by hand: exactly `parent[name]` for `name in TIER_A_INHERITED`
(`:190-191`) and `parent.get("PATH", "")` (`:200`). `TIER_A_INHERITED` (`:41-44`) is
`HOME, USER, LOGNAME, SHELL, TMPDIR, LANG, LC_ALL, LC_CTYPE, LC_MESSAGES, TZ` — **no `ORCA_*` name**.
Everything else there (`env[...] = …`, `env.pop(name, None)` at `:218`) writes the *constructed child* dict,
not the process environment. **No `ORCA_*` read.**

**C-4..C-7 — `turn_boundary.py:1917,1930,1935,1940`.** `:1917` `environ = env if env is not None else os.environ`
is blind spot 5 (an alias bound to a local), so it was traced: the alias is only ever **passed as an
argument** — `stop_hook_block_cap(environ)` (`:1930`), `stop_hook_run_id(env=environ)` (`:1935`),
`unbound_session_decision(..., env=environ)` (`:1940`, which itself only forwards it to
`stop_hook_block_cap(env)`, `:1796`). There is **no direct keyed read of the alias**, and the reads it
ultimately feeds are `:1077` and `:1345` — **already counted in section A**. Counting them again would
double-count.

**C-8, C-9 — `turn_boundary.py:2051,2052`.** The same alias shape, feeding `current_session_id(environ)`.
That function (`:1115-1117`) reads `SESSION_ID_ENV`, which is `"CLAUDE_CODE_SESSION_ID"` (`:1040`) —
**not an `ORCA_*` name**, which is why section A correctly omits it while the AST pass still *accounted* for
the read itself. **No `ORCA_*` read.**

**C-10, C-12 — `review_isolation.py:1017`, `:2197`.** Function **signatures** (`environ: Mapping[...] | None`).
Not reads.

**C-11 — `review_isolation.py:1045-1046`.** `env = os.environ if environ is None else environ` then
`env.get("PATH", os.defpath)`. **`PATH`, not an `ORCA_*` name.**

**C-13 — `review_isolation.py:2209-2211`.** `environ = os.environ if environ is None else environ` then
`environ.get("DEVELOPER_DIR", "")`. **`DEVELOPER_DIR`, not an `ORCA_*` name.**

**Result of the audit: every section-B and section-C item is dispositioned, and none of them is an
unaccounted `ORCA_*` read.** Section A's 14 is therefore the complete set of fixed-key `ORCA_*` reads in the
stated scope.

## 3. Residual blind spots that remain — stated, not hidden

`env_reads_v2.py`'s own docstring enumerates six shapes it still cannot resolve. Restated here so the limit of
this measurement travels with the number:

1. a **computed** key (f-string, `+`, `.format`, `%`);
2. a key read from a **container** or iterated in a loop *(occurs — `standalone_env.py:164` — dispositioned in §2)*;
3. a constant **imported from another module**;
4. a key arriving as a **function parameter**;
5. an **environ alias** bound to a variable and keyed at a different site *(occurs four times —
   `turn_boundary.py:1917`, `:2051`, `review_isolation.py:1045`, `:2209` — all dispositioned in §2)*;
6. environment **writes** (`subprocess(env=…)`, a constructed child dict), out of scope by definition — this
   tool answers "what does production code READ from the environment".

Shapes 1, 3 and 4 do not occur with an `ORCA_*` key anywhere in the swept scope: section B is the evidence
(its single entry is shape 2) and section C is the evidence that no `environ`/`getenv` line is unaccounted
for. **추론, not 사실:** "14 reads / 9 names" is therefore the complete count **of fixed-key reads in the
stated scope**, established by an AST pass whose misses are enumerated and whose leftovers are audited by
hand — not by an exhaustive proof. A dynamically-keyed `ORCA_*` read introduced later would surface in
section C, not in section A.

## 4. Classification of the 9 names

| name | reads | class | why |
|---|---|---|---|
| `ORCA_CLI_COMMAND` | 3 — `orca_runtime_harness.py:2217`, `run_logging.py:1531`, `turn_boundary.py:229` | **1** | it names the binary that is then executed |
| `ORCA_TERMINAL_HANDLE` | 4 — `orca_runtime_harness.py:2718,5935,8946,9649` | **1** | an identifier only an Orca runtime mints |
| `ORCA_QUIESCENCE_RUN_ID` | 1 — `turn_boundary.py:1345` | **4** | pins which Run a Claude Code Stop hook checks; the read itself runs no Orca command |
| `ORCA_QUIESCENCE_STOP_HOOK_BLOCK_CAP` | 1 — `turn_boundary.py:1077` | **4** | this boundary's own consecutive-block budget |
| `ORCA_OS43_COORDINATOR_LIVENESS` | 1 — `orca_runtime_harness.py:7241` | **4** | **newly inventoried (v3 row 53)** — an opt-out for this project's own liveness producer; `"0"/"false"/"no"` skips `_begin_turn_boundary_liveness`, which writes a run-scoped lease through `lease_keeper` (no Orca command) |
| `ORCA_SKILL_DIR` | 1 — `decision_contract.py:147` | **4** | names a Skill directory |
| `ORCA_OS40_RUNTIME_STATE_DIR` | 1 — `launcher.py:92` | **4** | this project's own storage |
| `ORCA_OS40_CHECKPOINT_DIR` | 1 — `launcher.py:107` | **4** | this project's own storage |
| `ORCA_CI_LANGGRAPH_LANE` | 1 — `ci_lane.py:481` | **4** | a CI lane selector |

**7 reads of 2 names are class 1; 7 reads of 7 names are class 4.** Of the three reads v1 missed, two
(`ORCA_QUIESCENCE_*`) belong to names already inventoried as class 4 (v2 row 33) — only their *read sites*
were uncounted — and one (`ORCA_OS43_COORDINATOR_LIVENESS`) was **absent from the inventory entirely** and is
added as row 53 in `32-dependency-inventory-v3.md`.

## 5. A note on how this file was produced

The iteration-3 draft of this file embedded only the first 100 lines of the tool's output and therefore
truncated section C to 5 of its 13 lines. That was caught before delivery by re-running the tool and comparing
its trailer, and the file now embeds the **complete** output. It is recorded here because it is the same class
of error — a partial read presented as a whole one — that F-001 twice penalised, and the audit in §2 covers
all 13 lines, not the 5 that were first visible.
