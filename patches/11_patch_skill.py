# -*- coding: utf-8 -*-
"""
SKILL.md 를 ASKCOS 실행 결과에 맞게 고친다.

  고치는 내용
    - 절차 5 : ASKCOS 실행과 10_askcos.py 를 필수 단계로 넣는다
    - ASKCOS 절 : 환경 요구(AVX), 가중치 내려받기, 올바른 엔드포인트,
                  온도 단위(섭씨), 역할 이름표 재분류를 적는다
    - 보고서 구성 5절 : 두 모델 비교를 요구한다
    - 8절 소제목 5, 6 : 조건 예측 한계와 환경 제약을 다시 쓴다
    - 검산 규칙 22~24, 중단 조건 1개 추가

  바꾸기 전 원문을 skill/synthesis-report/SKILL.md.bak 으로 남긴다.
  찾을 문장이 없으면 아무것도 바꾸지 않고 멈춘다.
"""
import os, sys, shutil

P = "skill/synthesis-report/SKILL.md"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
s = open(P, encoding="utf-8").read()
orig = s

EDITS = []

EDITS.append((
"5. **반응 조건** Parrot을 실행해 `parrot_raw.csv`를 저장하고, 화합물명으로 옮긴 `parrot_top3_named.csv`를 만든다. ASKCOS를 실행했으면 `askcos_raw.json`도 저장한다.",
"5. **반응 조건** Parrot을 실행해 `parrot_raw.csv`를 저장하고, 화합물명으로 옮긴 `parrot_top3_named.csv`를 만든다. ASKCOS context_recommender 컨테이너를 띄우고 `run_askcos.py`로 모든 반응을 보내 `askcos_raw.json`을 저장한 뒤, `10_askcos.py`로 `tables/askcos_top3.csv`와 `tables/conditions_model_compare.csv`를 만들고 `summary.json`의 `askcos` 항목을 채운다."))

OLD_ASKCOS = """## ASKCOS context_recommender
- **입력** JSON `{"smiles": "<반응 SMILES>", "reagents": [], "n_conditions": 3}`
- **실행** CPU Docker 이미지를 띄우고 `POST http://localhost:9901/api/v2/condition/FP`
- **출력** 후보마다 `agents`, `temperature`(K), `score`
- **해석 주의** 온도는 켈빈이다(°C = K − 273.15). `amt`는 단위가 정의되지 않아 쓰지 않는다. `score`는 시약 점수의 곱이며 수율이 아니다. Apple Silicon에서 Rosetta 2로 돌리면 AVX 명령어가 없어 TensorFlow 추론이 기동하지 않는다. 그 경우 실행하지 않았다고 쓰고, **반응 온도를 내는 모델이 없다는 사실**을 6절과 8절에 함께 적는다."""

NEW_ASKCOS = """## ASKCOS context_recommender
- **환경** 내부의 TensorFlow 2.7.4가 AVX 명령어를 요구한다. 애플 실리콘에서는 Rosetta 2도 QEMU도 컨테이너에 AVX를 전달하지 않아 추론이 기동하지 않는다. **x86_64 리눅스에서 실행한다.** 이 프로젝트는 GitHub Codespaces에서 돌렸다. 컨테이너 안에서 `grep -c avx /proc/cpuinfo`가 0이면 그 환경에서는 되지 않는다.
- **가중치 준비** 저장소를 받은 뒤 `bash scripts/download_trained_models.sh`를 먼저 돌린다. 기본 Dockerfile은 코드만 넣고 학습된 가중치는 넣지 않는다. 받지 않으면 `app/resources/models/context/v1/model.json`을 찾지 못해 요청이 HTTP 500으로 떨어진다.
- **실행** `docker build -t askcos_ctx:cpu .` 로 만든 뒤 가중치 폴더를 연결해 컨테이너를 띄운다. `curl localhost:9901/health`가 `{"message":"Alive!"}`를 내면 준비된 것이다.
- **입력** `POST http://localhost:9901/api/v1/condition`, 본문 `{"smiles": "<반응물>.<반응물>>><생성물>", "n_conditions": 3, "with_smiles": false, "return_scores": true}`
- **출력** 후보마다 `agents`(성분과 역할 이름표), `temperature`, `score`
- **해석 주의 — 온도 단위** `temperature`는 **섭씨**다. 켈빈으로 보고 273.15를 빼지 않는다. 이 프로젝트의 출력은 17.9에서 159.8 사이이고, 켈빈으로 읽으면 전부 영하 100도 아래가 되어 성립하지 않는다. 산화 반응이 상온 부근, 아미드 결합이 상온, 치환과 커플링이 100도 이상으로 나온 것과도 맞는다.
- **해석 주의 — 역할 이름표** 응답의 `REAGENT`와 `SOLVENT` 이름표는 모델 출력 자리 순서에 붙은 것이고 화합물의 화학적 역할과 일치하지 않는다. 이 프로젝트의 9개 반응 전부에서 용매로 알려진 화합물(DMF, 다이클로로메탄, 톨루엔)이 `REAGENT` 칸에, 시약으로 알려진 화합물(HATU, DIPEA, 트라이메틸알루미늄)이 `SOLVENT` 칸에 나왔다. **이름표를 쓰지 말고 화합물 정체로 다시 분류한다.** `CATALYST`는 그대로 쓴다. `10_askcos.py`가 이 재분류와 이온 쌍 묶기(예: 메톡사이드 이온 + 소듐 이온 → 소듐메톡사이드)를 한다. 보고서는 `askcos_top3.csv`의 `solvent`·`reagent`·`catalyst` 열을 그대로 쓴다.
- **해석 주의 — 그 밖** `agents`의 `REACTANT` 항목은 입력 문자열을 마침표로 쪼개 되돌린 것이어서 생성물이 섞여 들어온다. 조건 성분으로 쓰지 않는다. `score`는 후보 순위 점수이며 수율도 확률도 아니다. 성분이 모두 비어 있는 후보가 나온다. 그때는 "조건 지정 없음"으로 쓰고 빈칸을 추측으로 채우지 않는다."""

EDITS.append((OLD_ASKCOS, NEW_ASKCOS))

EDITS.append((
"| 5. 합성 조건 예측 결과 | 반응마다 상위 3개 후보와 화학적 검토. `review_flags`에 걸린 후보는 반드시 표시 | 표: `all_conditions_top3.csv` |",
"| 5. 합성 조건 예측 결과 | 반응마다 **두 모델의** 상위 3개 후보와 화학적 검토. 두 모델이 같은 성분을 제시한 반응을 짚는다. `review_flags`에 걸린 후보는 반드시 표시. ASKCOS 온도는 섭씨로 쓴다 | 표: `all_conditions_top3.csv` `askcos_top3.csv` `conditions_model_compare.csv` |"))

EDITS.append((
"5. 조건 예측의 한계 — 온도가 없는 점, 필수 촉매 누락, 성분끼리 반응하는 후보",
"5. 조건 예측의 한계 — API가 붙인 역할 이름표가 화학적 역할과 어긋나는 점, Parrot이 온도를 내지 않는 점, 필수 촉매 누락, 성분끼리 반응하는 후보, 두 모델이 서로 다른 조건을 제시한 반응"))

EDITS.append((
"6. 미수행 모델 — 어디까지 갔고 왜 멈췄는지",
"6. 실행 환경의 제약 — 어느 모델이 어떤 하드웨어 제약에 걸렸고 어떻게 우회했는지. 우회하지 못한 것이 있으면 어디까지 갔고 왜 멈췄는지"))

EDITS.append((
"21. `check_text.py` 가 지적 0개를 보고한다. (URL 철자, 단위, 지침 문장, 자료 밖 근거를 기계로 확인한다)",
"""21. `check_text.py` 가 지적 0개를 보고한다. (URL 철자, 단위, 지침 문장, 자료 밖 근거를 기계로 확인한다)
22. ASKCOS 온도를 섭씨로 썼다. 켈빈이라고 쓴 문장이나 273.15를 뺀 값이 없다.
23. ASKCOS 성분의 역할을 `tables/askcos_top3.csv`의 `solvent`·`reagent`·`catalyst` 열 그대로 썼다. API 응답의 `REAGENT`·`SOLVENT` 이름표를 그대로 옮긴 문장이 없다.
24. `tables/conditions_model_compare.csv`에서 두 모델 값이 모두 있는 반응은 5절에서 나란히 비교했다."""))

EDITS.append((
"- 보고서가 20쪽을 넘는다",
"""- `tables/askcos_top3.csv`가 없거나, 행 수가 (반응 수 × 3)과 다르다
- 보고서가 20쪽을 넘는다"""))

missing = [o for o, _ in EDITS if o not in s]
if missing:
    print("아래 문장을 찾지 못했다. 아무것도 바꾸지 않는다.\n")
    for m in missing:
        print("  -", m[:90], "...")
    sys.exit(1)

for o, n in EDITS:
    s = s.replace(o, n, 1)

shutil.copy2(P, P + ".bak")
open(P, "w", encoding="utf-8").write(s)

print(f"{len(EDITS)}곳 수정 완료")
print(f"원문 백업 : {P}.bak")
print(f"줄 수 : {len(orig.splitlines())} -> {len(s.splitlines())}")
print("\n바뀐 항목")
for t in ["절차 5 (ASKCOS 실행 필수화)",
          "ASKCOS 절 (환경·가중치·엔드포인트·온도 단위·역할 재분류)",
          "보고서 구성 5절 (두 모델 비교)",
          "8절 소제목 5 (조건 예측의 한계)",
          "8절 소제목 6 (실행 환경의 제약)",
          "검산 규칙 22~24",
          "중단 조건 1개"]:
    print("  -", t)
