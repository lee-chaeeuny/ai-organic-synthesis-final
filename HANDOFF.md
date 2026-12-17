# AI 신약 유기합성 기말 프로젝트 — 인수인계

갱신: 2026-12-17 03:45 (KST)
마감: **2026-12-22 (화) 오전 9시**
작업 환경: MacBook Air M4 / 16GB / macOS Sequoia 15.7.4 / Rosetta 2 설치됨

**남은 작업은 단 하나: solar-pro4 로 보고서 생성. 그 외에는 전부 끝났다.**

---

## 1. 지금 막혀 있는 것 — 크레딧

보고서를 쓸 solar-pro4 를 호출할 수단이 없다. 기술 문제가 아니라 결제·권한 문제다.
프롬프트(21,869자)는 완성되어 전송 직전까지 갔다.

| 경로 | 결과 |
|---|---|
| 덕성여대 AIMy 게이트웨이 | **402** — 이번 달 크레딧 2,000 소진 (opencode 가 claude-sonnet-5-5 로 2,019 사용). 매월 1일 갱신이라 1월 1일에야 참 |
| 개인 Upstage 계정 | **403** — 신규 계정에 무료 크레딧 없음, 결제수단 등록 요구 |

### 내일 시도할 것 (위에서부터)

1. **교수님이 단톡방에 공유한 API 키** — 쓰라고 주신 것. 남아 있는지 확인만 하면 된다.
   공유 키이므로 재생성 반복은 피하고 최종본 한 번만 뽑는 게 좋다.
2. **AIMy 웹 대시보드** (aimy.duksung.ac.kr, 왼쪽 `새 채팅`) — "무제한 모델은 웹 대시보드에서
   이용해 주세요"라는 안내가 있었다. Solar Pro 4 가 크레딧 없이 선택되는지 확인.
   되면 `--dump-prompt` 로 만든 파일을 붙여넣으면 된다.
3. **조교/교수님께 문의** — 과제가 solar-pro4 를 지정했는데 크레딧이 없다면 물어볼 만하다.
4. **결제수단 등록** (console.upstage.ai/billing) — 보고서 1회 생성 비용은 몇백 원 수준.

---

## 2. 완료된 것

### 환경 — 6/6 전부 설치 및 추론 검증

| 모델 | 담당 | 환경 | 아키텍처 |
|---|---|---|---|
| AiZynthFinder 4.4.1 | 합성경로 | `aizynth-env` | arm64 / py3.11 |
| SynthEx | 합성경로 | synthex uv venv | arm64 / py3.11 |
| Parrot | 합성조건 | `parrot_env` | **x86_64 (Rosetta)** / py3.8 |
| ASKCOS context_recommender | 합성조건 | Docker 이미지 빌드 완료 | linux/amd64 |
| DRFP | 산출율 | `rxn-env` | arm64 / py3.11 |
| rxn_yields | 산출율 | `yields-env` | **x86_64 (Rosetta)** / py3.8 |

### 생성된 결과

- **대상 물질**: 이매티닙 (C29H31N7O, MW 493.6). 선정 근거 문서 작성 완료.
- **합성 경로**: AiZynthFinder — 해결된 경로 86개, 반환 8개, 고유 반응 9건, top_score 0.994, 4.15초
- **합성 조건**: Parrot — 반응 9건 × 상위 15순위 = 135개. 화학명 변환표까지 생성
- **산출율**: 3개 모델(Buchwald-Hartwig / Suzuki / USPTO) × 9반응 = 27개 예측
- **구조 이미지**: 14장, 전부 고해상도 (분자 2200px, 반응식 3200px, 경로 트리 직접 렌더링)
- **skill**: `skill/SKILL.md` 완성 (모델 6종 GitHub, 섹션별 지시, 문체 규칙, 금지 표현 목록)
- **저장소**: `~/synthesis_project/imatinib-synthesis/` — git 커밋 완료 (`43ad13f`, 40개 파일, 3.5MB)

### 미완인 세부 항목

- **ASKCOS**: Docker 이미지는 빌드했으나 **서비스를 띄워 질의하지 않았다.**
  `sh scripts/serve_cpu_in_docker.sh` → `curl 0.0.0.0:9901/health` → 반응 9건 POST
- **SynthEx**: `data/routes/synthex_imatinib/` 에 `manifest.json`, `strategies.json` 만 있다.
  전략 단계까지만 가고 경로 생성 단계는 미완일 가능성이 높다. 로그 확인 필요.
  (`~/Desktop/synthex_log.txt`)

---

## 3. 보고서 생성 방법

### API 가 되는 경우
```bash
cd ~/synthesis_project/imatinib-synthesis
read -s BAZE_API_KEY && export BAZE_API_KEY     # 입력칸에 키 붙여넣기, 화면에 안 보임
python scripts/generate_report.py                                    # AIMy 게이트웨이
python scripts/generate_report.py --base-url https://api.upstage.ai/v1   # 개인 Upstage
```
결과는 `report/report.md` 에 저장된다.

### 웹 채팅으로 해야 하는 경우
```bash
python scripts/generate_report.py --dump-prompt
open report/
```
`report/prompt_for_web.txt` 를 전체 복사해 Solar Pro 4 채팅에 붙여넣는다.

### 문체가 어색할 때
**보고서 본문을 직접 고치면 안 된다** (배점 3번, 20점).
`skill/SKILL.md` 의 "문체 규칙 → 금지 표현" 목록에 단어를 추가하고 다시 생성한다.
버전을 남기려면 `--out report/report_v2.md`.

---

## 4. 보고서 생성 후 남은 일

1. `report.md` 를 docx 또는 pdf 로 변환 (최대 20장, 본문 11pt)
2. 그림이 제대로 들어갔는지 확인 (`data/figures/` 상대경로)
3. git 커밋 후 깃헙 푸시 — **공개/비공개 여부는 조교에게 확인할 것**
4. (선택) 추가점수 20점: 하네스별 비교(opencode/pi/feynman, skill 파일 동일),
   MOPAC 양자계산, EPISuite 물성 분석, Discovery Studio 3차원 구조 분석

---

## 5. 배점 대비 현황

| 배점 | 상태 |
|---|---|
| 합성 정보 제공 다양성 30점 | 6개 모델 전부 설치, 4개 결과 확보 — 만점권 |
| 보고서 가독성 30점 | 고해상도 이미지 14장 확보. 보고서 미생성 |
| 스킬 활용 재현성 20점 | SKILL.md 완성. 실제 생성 검증 안 됨 |
| 추가 20점 | 미착수 |

---

## 6. 알아둘 기술 사항

- **`parrot_env` 에서 rdkit 의 numpy 연동이 깨진다**
  (`compiled against API version 0xf but this version of numpy is 0xe`).
  추론은 정상이나 구조 그리기·fingerprint 변환은 `rxn-env` 또는 `aizynth-env` 에서 할 것.
- `simpletransformers.__version__` 속성 없음 → `importlib.metadata.version()` 으로 확인.
- Parrot 에 `rdchiral`, `rxnmapper`, `xmltodict` 미설치. 추론에는 불필요.
- AiZynthFinder 기본 경로 트리 렌더러는 약 1,100px 고정이라 인쇄 품질에 부족하다.
  `scripts/draw_routes_hq.py` 로 직접 렌더링한 `*_hq.png` 를 쓸 것.
- **API 키가 터미널 화면에 노출되었다.** AIMy 의 기존 키(`...2gW6`)는 삭제하고 새로 만들 것.

---

## 7. 보고서에 쓸 핵심 관찰 (분석 재료)

1. **같은 C–N 결합에 세 가지 활성화 전략**이 제시됐다 — 염소(SNAr), 설폭사이드/설폰(SNAr),
   브로민(Buchwald-Hartwig). 모델이 단일 해법이 아니라 대안을 제시한다는 증거.
2. **정책 확률의 비대칭** — 아미드 결합 형성은 0.6~0.8, 핵심인 피리미딘 C–N 결합은 0.001 미만.
   모델이 쉬운 반응에 자신 있고 어려운 반응에 자신 없다.
3. **Parrot 이 반응 유형을 구분한다** — 아미드에는 HATU/AlMe3, Buchwald-Hartwig 에는
   Xantphos + 탄산세슘, SNAr 는 이탈기에 따라 염기 조건과 산 조건으로 갈린다.
4. **수율 모델의 적용 범위 이탈** — Buchwald-Hartwig 모델이 실제 BH 반응(rxn006)에 최고값
   95.9% 를 줬다. 반면 Suzuki 모델은 −104.5% 같은 음수를 출력했다.
   **값이 그럴듯해 보인다고 타당한 예측은 아니라는 점**이 핵심. 음수는 쉽게 알아채지만
   84% 는 그냥 믿게 되므로 더 위험하다.
5. **경로 길이는 재고 설정에 좌우된다** — 2단계로 짧게 나온 것은 분자가 단순해서가 아니라
   재고에 ZINC 화합물 1,742만 개가 포함되어 고급 중간체를 구매 가능 물질로 취급했기 때문이다.
6. **재현성 제약** — Parrot 의 `tokenizers 0.12.1` 은 Apple Silicon 사전 빌드 휠이 PyPI 에
   존재하지 않아(cp37~cp310 전부 x86_64 만) 네이티브 재현이 불가능했고 Rosetta 2 로 우회했다.
   rxn_yields 도 같은 방식. 고정된 구버전 의존성이 재현성을 제약한다.

---

## 8. 파일 위치

```
~/synthesis_project/
├── imatinib-synthesis/          ← 제출용 저장소 (git 커밋 완료)
│   ├── skill/SKILL.md
│   ├── data/targets, routes, conditions, yields, figures
│   ├── scripts/ (7개)
│   ├── docs/SETUP_REPORT.md
│   └── report/                  ← 비어 있음. 여기에 보고서가 들어간다
├── aizynth_data/                AiZynthFinder 작업 폴더
├── Parrot/                      체크포인트 포함
├── rxn_yields/                  trained_models 817MB
├── synthex/                     .env 에 Gemini 키 (깃헙 금지)
├── askcos_context/              Docker 빌드 완료
├── figures/                     원본 이미지
└── SETUP_REPORT.md              설치 기록 전문
```

### 그 외
- 같은 마감일에 **딥러닝 기말 프로젝트**도 있다 (ChEMBL virtual screening + GNINA 도킹).
  GNINA 는 맥 미지원이므로 Colab 무료 GPU 사용 예정. 아직 착수 전.
- opencode 는 AIMy 크레딧 소진으로 사용 불가. 터미널로 작업 가능.
