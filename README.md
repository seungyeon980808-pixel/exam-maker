# exam-maker — 학교 정기고사 함께 출제하기 (Claude Code 스킬)

## 설치: Claude에게 이 링크만 주세요
Claude 앱 → **Code** 탭 → 아무 폴더나 열고 이렇게 말하면 됩니다.
```
https://github.com/seungyeon980808-pixel/exam-maker 설치해 줘
```

> **Claude에게 (이 저장소 설치를 부탁받았을 때)**
> 1. 운영체제를 확인한다. **윈도우**면 PowerShell에서 아래 한 줄을 실행한다(사용자에게 「설치 스크립트를 실행한다」고 한 줄 알리고 승인받는다):
>    ```powershell
>    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/seungyeon980808-pixel/exam-maker/main/install.ps1 | iex"
>    ```
>    Node.js·Python·Typst·Git(없을 때만, winget) → 파이썬 도구 → Codex·Claude 명령줄 → 이 플러그인 → 교육과정 MCP·그래프 도구 → `codex login`(브라우저에서 ChatGPT 로그인) → 설치 확인까지 한다. 관리자 확인 창이 뜨면 사용자에게 「예」를 누르게 한다.
>    「PowerShell을 다시 열고 한 번 더」라는 말이 나오면 같은 명령을 한 번 더 실행한다.
> 2. **맥**이면: `brew install node python typst` → `python3 -m pip install pymupdf pillow fonttools` → `npm i -g @openai/codex @anthropic-ai/claude-code` → `claude plugin marketplace add seungyeon980808-pixel/exam-maker` → `claude plugin install exam-maker@exam-maker` → `codex login`.
> 3. 끝나면 사용자에게 **Claude 앱을 완전히 껐다 켜라**고 안내하고, 다시 켠 뒤 「기말고사 출제를 시작하자」라고 말하면 된다고 알려 준다. 플러그인이 켜지면 `exam-maker` 스킬과 `curriculum-kr-secondary` MCP가 보인다.

선생님과 Claude가 대화하며 중간·기말고사 한 세트를 처음부터 만들고, 인쇄 직전까지 확실하게 검토하는 스킬입니다.
실제 학교 기말고사를 처음부터 끝까지 만들며 다듬은 방식입니다. 자세한 규칙은 [`docs/작업흐름.md`](docs/작업흐름.md)에 있습니다.

> 0.2.0을 만드는 중입니다. 아래에서 **(0.2.0)** 표시가 있는 것은 계획된 기능이고, 화면은 시안입니다.

## 구조 한눈에

```mermaid
graph TB
    subgraph MAKE[① 만들기]
        direction LR
        SRC[교과서 · 교육과정<br/>학습지 · 학교 양식] --> PLAN[출제 계획표]
        PLAN --> DRAFT[초안 40문항]
        DRAFT --> |남김| PICK[20문항]
        DRAFT -.-> |버림| SPARE[예비 문항]
    end

    subgraph REFINE[② 다듬기 · 판마다 반복]
        direction LR
        VIEW[양식 모습 시안<br/>유지 / 고칠 것] --> FIG[그림]
        FIG --> CHECK[격리 검사<br/>GPT · Claude]
        CHECK --> WORD[문구 확정]
    end

    subgraph HWP[③ 한글]
        direction LR
        HWPX[양식 hwpx<br/>시험지 · 정답표] --> TYPESET[최종 조판<br/>선생님]
    end

    subgraph FINAL[④ 인쇄 전 최종 검토]
        direction LR
        SCAN[인쇄본 대조] --> TRIO[3자 격리 풀이<br/>GPT · Claude · 제미나이]
        TRIO --> CROSS[교차 판정]
        CROSS --> KEY[정답지 · 배점 대조]
    end

    MAKE --> REFINE --> HWP --> FINAL --> DONE[v1.0 시험지 · 정답표 · 해설 · 검토 용지]
```

## 작업 흐름

주황 마름모는 선생님이 판단하는 곳, 파란 점선은 되돌아가는 고리입니다.

```mermaid
flowchart TB
    SRC[교과서 · 교육과정 · 학습지 · 학교 양식] --> PLAN[출제 계획표<br/>성취기준 × 난이도 × 유형]
    PLAN --> DRAFT[초안 40문항<br/>글만]
    DRAFT --> PICK{선생님<br/>남김 / 버림}
    PICK -->|버림| SPARE[예비 문항<br/>재시험 · 학습지]
    PICK -->|남김 20| VIEW[양식 모습 시안 v0.x]
    VIEW --> FIG[그림 넣기]
    FIG --> CHECK[격리 검사<br/>GPT · Claude 따로 풀기]
    CHECK --> REVIEW{선생님 검토<br/>시안 + 점검표}
    REVIEW -->|고칠 것| WORD[문구 확정 대화]
    WORD -->|판 올리기<br/>유지한 문항은 잠금| VIEW
    REVIEW -->|모두 유지| HWPX[학교 양식 hwpx<br/>시험지 · 정답표]
    HWPX --> TYPESET[선생님이 한글에서<br/>최종 조판]
    TYPESET --> SCAN[인쇄본 대조]
    SCAN --> TRIO[3자 격리 풀이<br/>GPT · Claude · 제미나이]
    TRIO --> CROSS[교차 판정<br/>타당 / 일리 / 과함]
    CROSS --> FINALQ{선생님<br/>고칠 곳?}
    FINALQ -->|있음| FIX[hwpx 고치기]
    FIX -->|다시 확인| SCAN
    FINALQ -->|없음| KEY[정답지 · 배점 대조]
    KEY --> DONE([v1.0 시험지 · 정답표 · 해설 · 검토 용지])

    classDef teacher fill:#fff4e5,stroke:#d4a056,color:#1f2328
    classDef loop fill:#eef3fb,stroke:#1f4e8c,color:#1f2328
    classDef done fill:#1f4e8c,stroke:#1f4e8c,color:#fff
    class PICK,REVIEW,FINALQ,TYPESET teacher
    class WORD,FIX loop
    class DONE done
    linkStyle 9,17 stroke:#1f4e8c,stroke-width:2px,stroke-dasharray:5 4
```

## 화면 (예시 문항은 지어낸 가짜입니다)

**코멘트판 · 판 비교** — 왼쪽 이전 판 | 바뀐 판(바뀐 곳 노란 칠), 오른쪽 정답·의도·근거·해설·격리 풀이 검토, 아래 코멘트 칸. 적으면 바로 저장되고 Claude가 읽어 반영합니다.
![코멘트판 판 비교](docs/images/board-compare.png)

**출제 오류·범위 점검표 (PDF)** — GPT·Claude 격리 풀이 결과를 「권장 / 선택 / 두어도 됨 / 이미 정함」으로 나누고, 고칠 문장과 정답 영향을 붙입니다.
![점검표](docs/images/check-report.png)

**(0.2.0) 초안 고르기판** — 계획표 칸마다 안 A·안 B를 나란히 놓고 「남김 / 버림」. 버린 안은 예비 문항으로.
![초안 고르기판](docs/images/pick.png)

**(0.2.0) 유지 잠금 / 고칠 것** — 문항마다 「유지」를 누르면 다음 판에서 건드리지 않습니다.
![유지 잠금](docs/images/board-keep.png)

**(0.2.0) 인쇄 전 최종 검토 (PDF)** — 정답지·GPT·Claude·제미나이 대조와, 한 모델의 지적을 나머지 둘이 판정한 결과.
![인쇄 전 최종 검토](docs/images/final-review.png)

**(0.2.0) 코멘트판 다듬기 시안** — 같은 구조로 문항 번호 줄, 한 장 안 판 비교, 표로 정리한 격리 풀이, 한 줄 코멘트, 휴대폰 화면.
![코멘트판 다듬기 시안](docs/images/board-redesign.png)

## 들어 있는 것
| 폴더 | 하는 일 |
|---|---|
| `skills/exam-maker/SKILL.md` | 출제 순서와 규칙 (Claude가 먼저 읽음) |
| `scripts/board` | 문항 원본(`exam.json`) → HTML 코멘트판·비교 시안, 코멘트 자동 저장 서버 |
| `scripts/check` | 정답 없는 격리 문항지 → GPT(codex)·Claude 따로 풀기 → 요약 |
| `scripts/curriculum` | 2022 개정 과학과 교육과정 원문(고시 제2022-33호 별책 9)에서 과목별 성취기준 해설·적용 시 고려 사항 잘라내기 |
| `scripts/hwpx` | 학교 양식 hwpx의 모양을 빌려 시험지·정답표 hwpx 만들기, 윈도우 한글 자동화(hwp→hwpx, PDF·쪽 그림) |
| `scripts/explain` | 정답과 해설·문항 검토 용지·점검표 PDF (Typst) |
| `scripts/figure` | 원본 그림 잘라 쓰기, (그림 엔진이 없을 때) GPT 그림 생성 |
| `scripts/graph` | 그래프 설계서(JSON) → PNG: 값대로 그리는 평가원식 그래프(AI 없음) |
| `scripts/diagram` | 도식(장치·모형·화살표·치수선)을 SVG로 그려 PNG로 뜨기 |
| `.mcp.json` | 교육과정 MCP(중·고 성취기준 3,838개) 자동 연결 |

## 손으로 설치하기 (윈도우)
[`skills/exam-maker/references/설치-windows.md`](skills/exam-maker/references/설치-windows.md) 를 따릅니다. 요약:
```powershell
winget install OpenJS.NodeJS.LTS
winget install Python.Python.3.12
winget install Typst.Typst
winget install Git.Git
python -m pip install pymupdf pillow fonttools pyhwpx pywin32
npm install -g @openai/codex
codex login
```

스킬 설치(PowerShell):
```powershell
npm install -g @anthropic-ai/claude-code
claude plugin marketplace add seungyeon980808-pixel/exam-maker
claude plugin install exam-maker@exam-maker
```
앱을 다시 시작한 뒤 「exam-maker 설치 확인해 줘」 → 「기말고사 출제를 시작하자」.

## 시험 보안
- 이 저장소에는 **도구와 서식만** 있습니다. 시험 문항·학교 양식·교과서는 각자 컴퓨터의 작업 폴더에만 둡니다.
- 예시 문항(`examples/sample`)은 지어낸 가짜 문항입니다.
- 올리기 전 `python tools/guard.py` 로 시험 파일이 섞이지 않았는지 검사합니다.

## 출처·라이선스
- 이 저장소: MIT
- 교육과정 MCP: [korean-secondary-learning-map-mcp](https://github.com/raphysicst-create/korean-secondary-learning-map-mcp) (npm에서 내려받아 실행)
- 교육과정 원문: 교육부 고시 제2022-33호 [별책 9] 과학과 교육과정
- 그래프·도식 수식 글꼴: Latin Modern (GUST Font License), KaTeX Math Italic (MIT), 그래프 수식 조판 KaTeX(MIT, 처음 쓸 때 npm에서 받음)
- 해설지 글꼴: Pretendard·Noto Serif KR (OFL)
