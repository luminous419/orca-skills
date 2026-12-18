# ORIGINAL_REQUEST (user, verbatim)

Recorded by the Coordinator at run open (run_cbeaf0ab09ba, 2026-12-17T15:03Z). Baseline main bd49055acf1555fc79ae563008aee9b9f6ffd3dc.

---

/orca-worker-reviewer-orchestration worker=claude-opus reviewer=codex-sol max-iterations=5 phases=analysis risk=high

# OS-53 — Independent Worker-Reviewer Orchestration Skill

## 1. 프로젝트 목표

Repository: luminous419/orca-skills

Expected main baseline:
bd49055acf1555fc79ae563008aee9b9f6ffd3dc

Jira:
https://luminous419.atlassian.net/browse/OS-53

이번 작업은 프로젝트의 핵심 방향을 Orca 확장 Skill에서 독립적인 AI Software Development Orchestration Skill로 전환하기 위한 ANALYSIS다.

Coordinator 및 Worker/Reviewer의 Jira 접근을 전제하지 않는다. 아래 내용을 작업 명세로 사용한다.

최종 제품은 Orca Desktop, Orca CLI, Orca Server, Orca runtime 및 Orca 내장 guide가 전혀 없는 컴퓨터에서도 독립적으로 설치하고 실행할 수 있어야 한다.

목표 Skill 이름:

`worker-reviewer-orchestration`

목표 사용자 인터페이스:

`/worker-reviewer-orchestration worker=Fable reviewer=gpt-6-astra-High <request>`

`/worker-reviewer-orchestration <request>`

Standalone이 기본 실행 방식이다. 사용자가 runtime=standalone을 명시할 필요가 없어야 한다.

기존 Orca Skill은 전환 기간의 compatibility 경로로 유지한다. 제거, 저장소 이름 변경, 기존 run migration은 이번 범위가 아니다.

## 2. 작업 제약

이번 run은 **ANALYSIS ONLY**다.

- Production code, 기존 Skill, validator, test, ROADMAP 등 tracked source를 수정하지 않는다.
- ANALYSIS 및 review에 필요한 run-scoped artifact만 생성한다.
- 새로운 구현, commit, push, PR 생성, merge, Jira 변경을 하지 않는다.
- 기존 terminal, run, worktree, 미커밋 파일을 임의로 삭제하지 않는다.
- Orca, Claude Code, Codex, Python 환경을 업그레이드하지 않는다.
- 기존 개발 orchestration의 Worker/Reviewer/FAR 호출 외 별도의 실제 모델 실험이나 추가 모델 호출은 하지 않는다.
- Permission 확대, 인증 변경, 전역 설정 변경은 하지 않는다.
- 필요한 추가 실증은 승인 대상과 비용·권한·검증 목적을 분석 산출물에 명시한다.

다음 기존 정책을 유지한다.

- Deterministic engine의 단일 실행 정책
- Bounded iteration 및 repair budget
- Mandatory Final Adversarial Review
- 기존 risk/quality/agent profile 분리
- Decision-first blocking 및 human authority
- Worker/Reviewer 독립성
- Fail-closed provenance
- No duplicate dispatch/settlement
- UNKNOWN 이후 자동 재전달 금지

## 3. 작업 시작 전 확인

현재 repository, branch, HEAD, origin/main, working tree, 열린 PR과 동일 목적의 기존 non-terminal run을 확인한다.

현재 설치 환경의 알려진 버전:

- Orca 1.4.197
- Claude Code 2.1.260
- Codex CLI 0.153.2

실제 환경과 설치된 Skill 버전을 확인하고 차이가 있으면 기록한다.

현재 알려진 Orca 1.4.197의 제약:

- orca agent launch가 지원되지 않는다.
- worker-start에는 --model과 --effort가 있으나 --terminal과 함께 사용할 수 없다.

이는 배경 정보이며 신규 독립 제품의 구현을 Orca 기능에 의존시키지 않는다.

이전 확인 기준 main CI가 실패 상태다.

https://github.com/luminous419/orca-skills/actions/runs/41474604544

OS-51에서 별도로 수정할 예정이다. 이번 ANALYSIS에서 우회하거나 수정하지 않는다.

Decision Policy/Gate의 explicit_user_authority evidence 불일치 역시 알려진 별도 결함이다.

첫 dispatch 전 decision ledger와 기존 실행 보호 조건을 확인한다. 유효한 NEEDS_INPUT을 CLEAR로 바꾸거나 evidence를 삭제해서 validation을 우회하지 않는다.

## 4. 기존 구현과 증거 조사

다음 티켓의 완료 범위를 구분한다.

- OS-27/40: Runtime-neutral deterministic workflow
- OS-37/48: Standalone CLI, PTY, capture, lifecycle, ownership
- OS-28~31/42: Decision policy, clarification, pause/resume
- OS-43/44: Watchdog 및 Coordinator turn-gap
- OS-49: Model-aware routing 기반
- OS-14 / PR #38~40: Orca 모델 검증 및 launch lease foundation

필수 검토 문서:

- docs/DETERMINISTIC_WORKFLOW.md
- docs/AGENT_EXECUTION_CONTRACT.md
- docs/STANDALONE_CLI_ADAPTER_PLAN.md
- docs/conformance/OS37_CONFORMANCE.md
- docs/COMPATIBILITY.md
- docs/OS-14-claude-driver-design.md
- docs/ROADMAP.md
- README.md
- INSTALL.md

OS-37의 historical real-agent R10 검증과 현재 shipped launcher의 지원 범위를 구분한다.

과거 mixed Claude/Codex harness의 성공을 신규 Skill entrypoint의 E2E 완료 근거로 사용하지 않는다.

## 5. 필수 분석 영역

### A1 — Orca Dependency Inventory

신규 Skill이 독립적으로 실행되기 위해 제거 또는 분리해야 할 Orca 의존성을 조사한다.

조사 대상:

- SKILL.md 및 prompt/template/review
- CLI entrypoint 및 launcher
- Python import closure
- Orca command/API 호출
- Orca environment variable, hook 및 guide
- Config 및 policy resolution
- Recovery/watchdog/status
- Audit/decision ledger/artifact
- Package manifest, mirror, validator 및 CI
- 설치·배포 문서

각 의존성을 다음과 같이 분류한다.

1. 실제 외부 Orca runtime 의존성
2. Orca 모듈에 대한 source-level coupling
3. 공통 정책 또는 schema의 결합
4. 이름만 남은 historical compatibility 요소
5. 선택적 legacy Orca 전용 기능

각 항목에 source path, function, line, 실제 호출 경로, 제거 필요 여부 및 재사용 가능성을 기록한다.

단순히 파일 이름에 orca가 포함된다는 이유로 필수 의존성이라고 판단하지 않는다.

### A2 — 공통 엔진과 정책 재사용

OS-40 deterministic graph와 AgentExecutionPort, OS-37/48 StandaloneAdapter 및 StandaloneRuntime을 검토한다.

변경 없이 재사용할 수 있는 영역과 adapter/composition boundary에서 변경할 영역을 구분한다.

새로운 workflow engine 또는 중복 policy engine을 제안하지 않는다.

기존 graph/state/routing contract lock과 validator의 변경 요구가 있는 경우 이유와 최소 범위를 명시한다.

### A3 — Prompt / Policy / Artifact 계약

다음 확인된 source coupling을 시작점으로 분석한다.

- launcher.py의 build_standalone_prompt_composer()
- _import_orca_runtime()
- orca_runtime_harness.py의 dispatch_context()
- decision_contract.py의 candidate_skill_paths()/resolve_policy()
- task_context.py
- run_logging.py

Standalone prompt 생성이 Orca runtime harness 및 기존 SKILL.md 경로에 의존하는 부분을 조사한다.

공통 Task Context, Review Context, Quality Gate, Risk, Decision Contract를 중복 구현하지 않고 공유할 방법을 비교한다.

추가 조사:

- WORKER.md / REVIEW.md와 run-scoped phase artifact 계약의 일치 여부
- Final Reviewer 전용 계약의 전달 여부
- Correction 및 validation repair의 실제 입력
- Approved baseline 및 previous findings
- Project_root / worktree / drill-down 일치
- Recovery 후 policy 및 quality profile의 재해석 가능성
- Audit 및 final-review provenance가 Orca command 없이 성립하는지

미검증 가설과 실제 코드에서 확인된 결합을 구분한다.

### A4 — Standalone Multi-Agent Routing

현재 StandaloneRuntime은 run당 하나의 profile을 사용한다.

다음 호출 경로에서 역할별 profile/driver 선택이 가능한지 분석한다.

- Initial launch
- session_for()
- Preflight
- Worker
- Phase Reviewer
- Correction
- Downstream revalidation
- Validation repair
- Fresh Final Reviewer
- Session adoption
- Resume
- Watchdog recovery
- Profile migration
- Journal 및 immutable authority binding

단일 Profile을 여러 Profile로 바꾸는 것만으로 완료하지 않는다.

기존 profile_digest와 content-addressed profile archive, durable launch authority 및 recovery binding을 보존하는 방법을 검토한다.

기존 단일-profile 실행의 호환성과 신규 역할별 routing의 versioning을 구분한다.

### A5 — OS-52 Model Catalog 및 모델 검증

OS-52의 범위:

- Model Catalog
- Model alias 및 fully qualified model ID
- Reasoning effort
- Explicit/default/phase/final reviewer resolution
- Provider-specific launch 및 검증 계약

OS-53의 범위:

- 독립 Skill entrypoint
- Standalone role-aware driver/profile 선택
- 실행 및 복구 binding
- 독립 패키징 및 E2E

두 티켓이 동일 기능을 중복 구현하지 않도록 경계를 제안한다.

Claude 선택 이름:

- Fable
- Opus
- Sonnet
- Haiku

Codex 선택 이름:

- gpt-6-astra-Low
- gpt-6-astra-Medium
- gpt-6-astra-High
- gpt-6-astra-Extra-High
- gpt-6-astra-Max
- gpt-6-astra-Ultra

위 값은 사용자-facing selection 요구사항이다. 설치된 CLI의 실제 model ID, effort 지원, account availability가 검증됐다고 가정하지 않는다.

OS-37의 launch_with_prompt에서는 실제 작업이 process creation 시 전달될 수 있다.

이를 OS-49의 verification-before-delivery 및 pair independence 계약과 비교한다.

다음 후보를 조사하되 아직 채택하지 않는다.

- Typed direct CLI launch
- Post-ready delivery
- Provider-specific structured verification
- 기존 OS-14의 launch lease / hosted verification 개념 재사용

같은 모델의 effort 차이를 독립 모델 근거로 사용하지 않는다.

실행 인자, CLI-reported identity, 실제 적용 모델, server-independent evidence를 구분한다.

### A6 — 독립 운영 및 복구

다음 기능이 Standalone에서 실제로 지원되는 범위를 조사한다.

- Run status
- Human clarification
- Durable pause/resume
- Cancellation
- Process ownership
- Watchdog observation
- Stale run recovery
- Out-of-band recovery

기존 OS-43/46/47 및 OS-6과 중복되지 않도록 책임을 구분한다.

특히 OS-47의 미해결 항목 중 신규 독립 Skill의 안전한 MVP 출시 전에 반드시 해결해야 하는 항목을 선별한다.

기존 safety defect를 단순히 후순위로 이동하거나 새로운 구현에서 우회하지 않는다.

### A7 — 독립 Skill 설치 및 패키징

현재 다음 파일을 조사한다.

- scripts/release_manifest.py
- scripts/build_release.py
- scripts/verify_package.py
- scripts/validate_skills.py
- scripts/validate_workflow_graph_docs.py
- .github/workflows/ci.yml
- requirements-langgraph.txt

기존 두 Skill에 고정된 package manifest 및 validator 계약을 확인한다.

신규 Skill만 별도 설치한 환경에서 repository source나 기존 Orca Skill을 참조하지 않아야 한다.

공통 코드의 단일 source of truth와 package mirror 일관성을 보존하는 방안을 비교한다.

지원 host의 최초 범위는 Claude Code를 후보로 검토하며 macOS/Linux 및 Codex host 지원 여부는 근거에 따라 구분한다.

### A8 — 개발 순서 및 티켓 경계

다음 작업들의 의존성과 재사용 범위를 분석한다.

- OS-53 독립 제품
- OS-52 Model Catalog
- OS-51 CI 정상화
- Decision Policy/Gate 신규 Bug 후보
- OS-46 recovery
- OS-47 standalone hardening
- OS-14 회사 환경 검증

분석/설계는 현재 main에서 진행할 수 있지만 production 변경 병합 전 baseline health를 확보한다.

OS-14의 Orca 전용 driver 완성이나 Orca 업그레이드를 독립 제품의 선행조건으로 전제하지 않는다.

여러 개의 독립적인 검증 가능한 구현 단위로 분해한다.

필요한 후속 Jira 티켓은 제안만 하고 생성하지 않는다.

ROADMAP 현행화 방향도 제안한다. 실제 문서는 수정하지 않는다.

## 6. 필수 ANALYSIS 산출물

Run-scoped ANALYSIS.md에 최소 다음 내용을 포함한다.

1. Executive Summary
2. Current Architecture
3. Orca Dependency Inventory
4. Reuse / Adapt / Extract / Replace / Retain Matrix
5. Standalone Multi-Agent Routing Gap
6. Prompt / Policy / Artifact Consistency Analysis
7. Model Verification Feasibility
8. Recovery and Safety Prerequisites
9. Independent Skill Packaging Gap
10. Alternative Approaches and Trade-offs
11. Proposed OS-52 / OS-53 Scope Boundary
12. Proposed Implementation Work Packages and Dependencies
13. Revised Roadmap Proposal
14. Acceptance Criteria
15. Unverified Claims / Required Experiments
16. Open Decisions Requiring User Authority

각 주요 결론은 현재 source path와 line, 실제 코드 또는 문서 근거를 갖는다.

사실, 추론, 가설, 설계 제안, 미검증 항목을 명확히 구분한다.

## 7. Reviewer 집중 검토 사항

Reviewer는 다음 사항을 독립적으로 검증한다.

1. 독립 제품의 정의가 단순한 adapter 추가 또는 rename으로 축소되지 않았는가?
2. 실제 Orca 의존성 및 import closure를 충분히 조사했는가?
3. 일반 launcher와 historical experimental harness를 혼동하지 않았는가?
4. 기존 정책·검증·ownership 보호를 약화시키지 않는가?
5. OS-52와 OS-53의 책임이 중복되지 않는가?
6. Role-aware routing의 recovery 및 immutable binding까지 포함했는가?
7. 모델 지정과 모델 검증을 구분했는가?
8. 기존 OS-51/Decision Gate/OS-47의 결함을 숨기지 않았는가?
9. 미검증 사항을 사실 또는 완료로 기술하지 않았는가?
10. 실제 구현 전 결정해야 하는 사용자 권한 사항이 식별됐는가?

ANALYSIS phase의 독립 검토와 기존 필수 Final Adversarial Review를 수행한다.

최종 결과에는 다음 내용을 기록한다.

- ANALYSIS 산출물 경로
- Phase Review 결과
- Final Adversarial Review 결과
- Decision Ledger 상태
- 핵심 분석 결론
- 미해결 의사결정
- 다음 PLAN/DESIGN 진입 가능 여부

**이번 run에서 PLAN, DESIGN 또는 IMPLEMENTATION으로 자동 진행하지 않는다.**
