# my-agents

Claude Code와 Codex에 같은 작업 방식을 심는 개인 에이전트 설정입니다.
지침·역할·스킬을 한 곳에서 쓰고, 두 도구의 설정 파일은 거기서 생성합니다.

## 왜 만들었나

에이전트에게 일을 맡기면 두 가지가 흔들립니다. 결과의 품질이 세션마다 달라지고, 내 프로젝트에서
무엇이 왜 바뀌었는지 내가 모르게 됩니다. 에이전트가 일하고 사람은 승인 버튼만 누르는 상태가 쌓이면
그것이 인지부채가 됩니다. 이 저장소는 그 두 가지를 막기 위한 규칙을 담고 있습니다.

- **일관된 품질.** 어떤 세션이든 같은 순서로 일합니다. 묻고, 계획하고, 승인받고, 구현·검증·리뷰를 반복한 뒤 보고합니다.
- **인지부채를 남기지 않기.** 만들기 전에 인터뷰로 의도를 맞추고, 끝나면 완료 조건과 대조한 결과를 보고받아 직접 검수합니다. 무엇을 만들지와 그대로 됐는지는 사람이 압니다.
- **사람은 양끝에서만 개입.** 사람은 시작(인터뷰·계획 승인)과 끝(검수)에만 들어갑니다. 그 사이는 에이전트가 승인을 다시 기다리지 않고 스스로 돕니다.
- **만드는 쪽과 검증하는 쪽의 분리.** 구현한 에이전트가 자기 결과를 통과시키지 못합니다. 리뷰와 보안 감사는 별도 역할이 맡습니다.
- **작업에 맞는 모델 배분.** 탐색·구현·리뷰를 역할로 나누고 역할마다 모델을 정해, 모든 일에 가장 비싼 모델을 쓰지 않습니다.
- **두 도구, 한 원본.** Claude Code와 Codex의 설정을 따로 관리하면 어긋납니다. `shared/`만 고치면 양쪽에 같은 내용이 반영됩니다.

## 작업 흐름

![인터뷰와 계획 승인을 거쳐 작업 루프를 돌고 보고를 다듬어 검수와 커밋으로 끝나는 작업 흐름](docs/workflow.svg)

검은 테두리는 사람이 결정하는 지점, 회색 테두리는 필요할 때만 위임하는 보조 역할이고 파란 상자는 에이전트가 수행하는 단계입니다.
사람은 계획을 승인할 때와 결과를 검수할 때만 들어가고 작업 루프를 두른 회색 점선 안은 에이전트가 승인을 다시 기다리지 않고 돕니다.

1. **인터뷰.** 코드와 문서로 알 수 있는 것은 에이전트가 먼저 조사합니다. 남은 불확실성은 한 번에 1~4개씩 선택지와 추천안을 붙여 묻고, 답에 따라 이어갑니다. 깊이는 불확실성과 영향에 비례합니다.
2. **계획.** 요청 이해, 완료 조건, 검증 방법을 제시합니다. 영향이 크면 설계도 함께 제시합니다.
3. **승인.** 사용자가 명시적으로 동의한 뒤에만 구현을 시작합니다. 실행 권한이 넓다고 승인을 건너뛰지 않습니다.
4. **작업 루프.** 단위별로 구현하고 검증한 뒤 구현자와 분리된 reviewer가 리뷰합니다. 결함은 고치고 다시 검증·리뷰합니다. 같은 실패가 반복되거나 승인 범위를 바꿔야 하면 멈추고 사람에게 돌아옵니다.
5. **결과 보고와 검수.** 완료 조건을 대조해 변경·검증·리뷰 결과와 남은 문제를 보고하고 턴을 끝냅니다. 검수는 자동으로 통과되지 않습니다.
6. **커밋.** 검수에서 승인하면 커밋합니다. 푸시와 배포는 요청할 때만 합니다.

순수 질문, 읽기 전용 조사, 그리고 의도가 명확하고 영향이 작아 쉽게 되돌릴 수 있는 간단한 요청은 이 흐름을 타지 않고 바로 처리합니다.

규칙의 정본은 두 파일입니다. `shared/instructions.md`는 항상 로드되는 요약과 판단 기준이고,
`shared/skills/ratelflow/SKILL.md`는 각 단계의 수행 방법입니다. 이 README는 그 내용을 소개할 뿐 규칙으로 쓰이지 않습니다.

### 글 다듬기와 화면 나누기

한국어 글은 번역투와 결산 문구를 피하는 문체 규칙(`shared/rules/common/korean-writing.md`)을 따릅니다.
보고와 문서뿐 아니라 UI 문구, 오류·알림 메시지 같은 제품 문구도 대상입니다.

- **문서와 제품 문구.** 새로 쓰거나 크게 고친 README·PR 설명과 문장 단위 이상의 제품 문구는 `humanize-korean` 스킬을 쓸 수 있으면 내보내기 전에 한 번 윤문합니다. 설치 방법은 아래 도구별 메모에 있습니다.
- **턴을 끝내는 보고.** 메인이 Codex가 아니고 `codex` CLI를 쓸 수 있으면 계획·결과 보고는 보내기 전에 Codex가 같은 스킬로 한 번 윤문합니다. 메인이 초안과 대조해 사실이나 판단이 바뀐 부분은 초안을 씁니다. Codex를 쓸 수 없으면 초안을 그대로 보냅니다.

Herdr 안에서 실행 중이면(`HERDR_ENV=1`) 화면을 나눠 보여 줍니다. 오래 걸리는 명령이나 다른 에이전트는 옆 pane에,
독립된 작업 단위는 tab에, 다른 프로젝트나 worktree는 workspace에 둡니다. 사용자의 포커스는 옮기지 않습니다.

## 역할과 모델

메인 세션이 요청 이해·인터뷰·계획·통합 판단을 맡고, 나머지를 역할에 위임합니다.

| 역할 | 하는 일 | 쓰기 | Claude | Codex |
| --- | --- | --- | --- | --- |
| `scout` | 파일과 호출 경로 탐색 | 없음 | `sonnet` | `gpt-5.6-terra` |
| `implementer` | 일반 구현과 버그 수정 | 있음 | `opus` | `gpt-5.6-terra` |
| `implementer_deep` | 동시성·호환성·마이그레이션 등 어려운 구현 | 있음 | `opus` | `gpt-5.6-sol` |
| `reviewer` | 구현 후 독립 리뷰 | 없음 | `fable` | `gpt-6-astra` |
| `auditor` | 보안 관점의 감사 | 없음 | `fable` | `gpt-6-astra` |
| `scribe` | 문서 갱신 | 있음 | `sonnet` | `gpt-5.6-terra` |

표의 모델은 `adapters/*.json`이 정본이며, 생성된 글로벌 지침의 라우팅 표와 역할 파일이 같은 값에서 만들어집니다.
추론 강도(effort·reasoning)는 역할에 고정하지 않고 작업의 난도와 위험에 맞춰 실행할 때 고릅니다.

모델을 쓸 수 없거나 사용 한도가 부족할 때만 대체 순서에서 한 단계씩 낮춰 재시도하고, 바뀐 모델을 사용자에게 알립니다.
코드·테스트 실패나 비용 절약은 하향 사유가 아닙니다.

- Claude: `fable → opus → sonnet → haiku`
- Codex: `gpt-6-astra → gpt-5.6-sol → gpt-5.6-terra → gpt-5.6-luna`

이 저장소는 실행기가 아니라 지침·설정 생성기입니다. 역할 선택, 대체 재시도, 추론 강도 선택은 지침을 읽은 에이전트가
런타임이 지원하는 수단으로 수행합니다. 읽기 전용 역할의 "쓰기 없음"도 Claude에서는 도구 목록과 지침으로,
Codex에서는 `sandbox_mode`로 표현할 뿐이며 실제 격리는 실행 환경에서 확인해야 합니다.

## 구조

```text
shared/
  instructions.md          항상 로드되는 공통 작업 지침
  rules/common/            글로벌 지침에 포함되는 공통 규칙
  rules/typescript/        TS·JS 작업 때 읽는 규칙
  skills/ratelflow/        두 도구가 함께 쓰는 스킬
  roles/                   역할별 책임과 완료 조건
  templates/               선택적으로 쓰는 HTML 문서 템플릿
adapters/
  claude.json              Claude의 역할별 모델·도구·대체 순서
  codex.json               Codex의 역할별 모델·권한·대체 순서
scripts/generate.py        도구별 파일 생성과 최신 상태 검사
scripts/install.py         기존 설정을 보호하며 링크·역할 파일 설치
generated/                 생성 결과 (직접 편집하지 않음, git 제외)
install.sh                 생성과 설치 진입점
tests/                     생성기와 설치기 테스트
docs/                      작업 흐름 도식, 설정 상세도, 과거 자료, 아이디어 메모
```

![원본에서 설치까지의 경로, 글로벌 지침의 구성, 역할과 모델, 작업 흐름, 한국어 글을 다듬는 세 단계, 저장소 밖 구성을 담은 my-agents 설정 상세도](docs/agent-setup.png)

위 그림의 원본은 `docs/agent-setup.html`입니다. 구성을 한눈에 보려고 옮겨 그린 것이라 규칙으로 쓰이지 않습니다. `shared/`나 `adapters/`를 바꾸면 HTML을 고친 뒤 창 너비 960px, 2배율, 라이트 테마로 찍고 내용 높이에 맞춰 잘라 256색으로 줄입니다.

공통 규칙은 글로벌 지침에 직접 포함되므로 Claude의 `@import`나 `.claude/rules` 자동 발견에 의존하지 않습니다.
TypeScript 규칙은 필요할 때 `~/.agents/my-agents/rules/typescript/`에서 읽도록 지침이 안내합니다.
역할 책임은 `shared/roles/`에 한 벌만 있고, `frontmatter`는 `description: 한 줄 설명` 형식만 씁니다.

## 설치와 업데이트

Python 3.9 이상과 Bash가 필요합니다. 별도 Python 패키지는 필요 없습니다.

```bash
./install.sh             # 생성 + 두 도구 설치
./install.sh --claude    # Claude만
./install.sh --codex     # Codex만
```

`shared/`나 `adapters/`를 고친 뒤 `./install.sh`를 다시 실행하고 새 에이전트 세션을 시작합니다.

| 설치 위치 | 원본 | 방식 |
| --- | --- | --- |
| `~/.claude/CLAUDE.md` | `generated/claude/CLAUDE.md` | 링크 |
| `~/.codex/AGENTS.md` | `generated/codex/AGENTS.md` | 링크 |
| `~/.claude/agents/*` | `generated/claude/agents/*` | 링크 |
| `~/.codex/agents/*.toml` | `generated/codex/agents/*` | 파일 복사 |
| `~/.claude/skills/<이름>`, `~/.agents/skills/<이름>` | `shared/skills/<이름>` | 링크 |
| `~/.agents/my-agents/rules`, `templates` | `shared/rules`, `shared/templates` | 링크 |
| `~/.claude/templates` | `shared/templates` (예전 참조 호환) | 링크 |

`CODEX_HOME`을 지정하면 그 디렉터리에도 Codex 글로벌 지침과 역할을 설치합니다.
설치기는 `settings.json`, `config.toml`, MCP, 플러그인 설정을 바꾸지 않으며, 프로젝트를 만들거나 수정하지도 않습니다.
새 세션에서 지침이 실제로 로드되는지와 모델을 쓸 수 있는지는 설치기가 검증하지 않습니다.

### 기존 설정 보호

- 이 저장소를 가리키는 링크만 새 링크로 바꿉니다. 실제 파일·폴더, 다른 곳을 가리키는 링크, 깨진 외부 링크는 그대로 둡니다.
- 설치 경로의 상위 디렉터리가 링크이면 그 안에 쓰지 않습니다.
- Codex 역할은 `agents/.my-agents-installed.json`의 SHA-256 기록과 내용이 같은 파일만 갱신합니다. 설치 후 직접 고친 파일은 충돌로 보고하고 보존합니다.
- 역할이나 스킬을 원본에서 지우면 다음 설치 때 정리합니다. 대상은 이 저장소를 가리키는데 원본이 사라진 링크와, 설치 기록과 내용이 같은 Codex 역할 파일뿐입니다. `--claude`와 `--codex`는 각자의 설치 위치만 정리합니다.
- 삭제된 Codex 역할 파일이 설치 후 수정되었거나 링크·폴더로 바뀌어 있으면 지우지 않고 한 번 충돌로 보고한 뒤 설치 기록에서 뺍니다. 설치 기록의 잘못된 이름도 같은 방식으로 처리합니다. 그 파일은 이후 사용자 소유로 남고 다음 설치부터는 보고하지 않습니다.
- 충돌은 건너뛰고 나머지를 설치하되 종료 코드 1을 반환합니다.
- `generated/`에 예상 밖 파일이나 링크가 있으면 설치를 중단합니다. 생성기는 파일을 임의로 지우지 않으므로, 삭제한 역할의 생성 파일은 직접 지운 뒤 다시 설치합니다.
- 예전에 `~/.claude/rules`로 연결했던 이 저장소의 링크는 해제합니다. 공통 규칙이 글로벌 지침에 들어 있어 중복 적용되기 때문입니다. 사용자가 따로 만든 rules는 유지합니다.

저장소 안의 `.claude/`, `.codex/`, `.agents/skills/`는 예전 설치 경로를 위한 호환 링크입니다. 직접 편집하지 않습니다.

개인 홈을 건드리지 않고 설치를 확인하려면 다음과 같이 실행합니다. 이 모드에서는 `CODEX_HOME`에 쓰지 않습니다.

```bash
MY_AGENTS_HOME=/tmp/my-agents-check ./install.sh
```

## 검증

```bash
python3 scripts/generate.py --check
python3 -m unittest discover -s tests -v
bash -n install.sh
```

생성 검사는 원본 대비 누락·변경·예상 밖 생성 파일을 확인합니다. 테스트는 공통 내용의 양쪽 전파, 모델 연결과 대체 순서 검증,
설치 반복 실행, 기존 링크 이전, 사용자 파일·외부 링크 보호, 삭제된 역할의 정리를 확인합니다.

## 도구별 메모

**Claude 모델 별칭.** 어댑터의 모델명은 Claude Code 별칭이며 버전을 고정하지 않습니다. Claude Code가 별칭을 계열별 최신 모델로
해석하므로 설정을 바꾸지 않아도 새 세대를 따라갑니다. 2026-11-27 기준 Claude Code 2.1.332에서 `fable`은 Claude Fable 5.2로
해석됩니다. Agent 도구의 model 오버라이드도 별칭만 받으므로 전체 모델 ID 대신 별칭을 유지합니다. 특정 버전에 고정해야 하면
어댑터를 바꾸지 말고 `ANTHROPIC_DEFAULT_<ALIAS>_MODEL` 환경 변수로 별칭의 대상을 지정합니다.

**Claude 서브에이전트의 지침.** Claude Code는 커스텀 서브에이전트에 `~/.claude/CLAUDE.md`를 자동으로 넣어 줍니다.
그래서 생성된 Claude 역할 파일은 글로벌 지침을 다시 읽으라고 지시하지 않습니다. Codex 역할 파일은 `~/.codex/AGENTS.md`를 읽도록 안내합니다.

**Codex 역할 파일.** Codex 0.153.4는 역할 실행 시 `O_NOFOLLOW`로 파일을 읽습니다. 링크로 설치하면 목록에는 보여도
`agent type is currently not available`로 실패하므로 일반 파일로 복사합니다. `AGENTS.override.md`처럼 우선순위가 높은 지침이
있으면 생성된 지침이 가려질 수 있습니다.

**Orca의 `spawn_agent`.** `fork_turns="all"`이면 부모 모델을 상속합니다. 역할별 모델을 쓰려면 `agent_type`과 함께
`fork_turns="none"`과 역할의 `model`을 명시하고 필요한 문맥을 전달합니다. 실행 기록에서 scout `gpt-5.6-terra`와
reviewer `gpt-6-astra`를 확인했습니다(2026-09-09).

**humanize-korean 스킬.** 한국어 문체 규칙은 [Humanize KR(im-not-ai)](https://github.com/epoko77-ai/im-not-ai)의
패턴을 요약한 것입니다(MIT License). 문서·제품 문구 윤문과 보고 다듬기는 그 스킬에 맡깁니다. 스킬이 없으면 문서와 제품 문구에는 문체 규칙만 적용되고 보고는 Codex가 문장과 흐름만 다듬습니다.
설치기는 플러그인과 외부 스킬을 설치하지 않으므로 따로 설치합니다.

- Claude는 `claude plugin marketplace add epoko77-ai/im-not-ai` 뒤 `claude plugin install humanize-korean@im-not-ai`로 설치합니다.
  올릴 때는 `claude plugin marketplace update im-not-ai`와 `claude plugin update humanize-korean@im-not-ai`를 차례로 실행합니다.
- Codex는 저장소를 클론한 곳에서 `./install.sh --codex-only`로 `~/.codex/skills/humanize-korean` 링크를 만들고 `./update.sh --codex-only`로 올립니다.
  `--codex-only`를 빼면 Claude 쪽에도 스킬이 링크로 깔려 플러그인과 겹칩니다. 보고 다듬기는 Codex 쪽에 깔린 이 스킬을 씁니다.

스킬은 작업 디렉터리의 `_workspace/`에 중간 산출물을 남기므로 윤문 결과를 반영한 뒤 이번 실행이 만든 폴더만 지웁니다. 이 저장소는 `_workspace/`를 Git에서 제외합니다.
보고 다듬기는 임시 디렉터리에서 실행하므로 저장소에 `_workspace/`가 생기지 않습니다.

## 과거 자료

- `docs/legacy-agent-workflow.html`: 이전 워크플로 도식입니다. 퀴즈를 필수 관문으로 두던 시절의 그림이며 현재 규칙이 아닙니다.
- `docs/legacy-project-template.md`: 예전 Claude 프로젝트 규칙 템플릿입니다.
- `docs/model-routing-concept.md`: 두 도구의 모델을 섞어 쓰는 구상 메모입니다. 아직 적용하지 않았습니다.
