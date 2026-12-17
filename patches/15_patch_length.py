# -*- coding: utf-8 -*-
"""
SKILL.md 에 표 중복 금지 규칙을 넣어 보고서 분량을 줄인다.

  문제
    ASKCOS 를 넣은 뒤 보고서가 24쪽이 되어 20쪽 제한을 넘었다.
    같은 수치가 표 세 개에 중복으로 들어갔기 때문이다.
      - all_conditions_top3.csv   (Parrot 9반응 × 3후보)
      - askcos_top3.csv           (ASKCOS 9반응 × 3후보)
      - conditions_model_compare.csv  (위 둘을 나란히 담은 표)
    마지막 표 하나에 두 모델 값이 모두 있으므로 앞의 두 표는 중복이다.

    4절의 전체 반응 표도 반응물·생성물 한글 이름 때문에 네 쪽을 차지한다.
    그 이름들은 같은 절의 반응식 그림에 이미 들어 있다.

  고치는 내용
    - 5절 : conditions_model_compare.csv 하나만 넣게 한다
    - 4절 : all_reactions.csv 에서 반응물·생성물 열을 빼게 한다
    - 보고서 구성에 분량 규칙을 한 줄 넣는다

  원문은 SKILL.md.bak 으로 남긴다.
"""
import os, sys, shutil

P = "skill/synthesis-report/SKILL.md"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
s = open(P, encoding="utf-8").read()

EDITS = []

EDITS.append((
"| 5. 합성 조건 예측 결과 | 반응마다 **두 모델의** 상위 3개 후보와 화학적 검토. 두 모델이 같은 성분을 제시한 반응을 짚는다. `review_flags`에 걸린 후보는 반드시 표시. ASKCOS 온도는 섭씨로 쓴다 | 표: `all_conditions_top3.csv` `askcos_top3.csv` `conditions_model_compare.csv` |",
"| 5. 합성 조건 예측 결과 | 반응마다 **두 모델의** 상위 3개 후보와 화학적 검토. 두 모델이 같은 성분을 제시한 반응을 짚는다. `review_flags`에 걸린 후보는 반드시 표시. ASKCOS 온도는 섭씨로 쓴다 | 표: `conditions_model_compare.csv` **한 개만** 넣는다. 이 표에 두 모델 값이 모두 들어 있다. `all_conditions_top3.csv` 와 `askcos_top3.csv` 를 따로 넣으면 같은 수치가 세 번 나온다 |"))

EDITS.append((
"| 4. 합성 경로 예측 결과 | 탐색 통계 / 고유 반응 전체 / 같은 결합에 대한 서로 다른 활성화 전략 / 개별 반응식 / **SynthEx 전략과 경로, 두 모델의 접근 차이** | 그림: 경로 트리·반응식, 표: `route_steps.csv` `route_alternatives.csv` `all_reactions.csv` |",
"| 4. 합성 경로 예측 결과 | 탐색 통계 / 고유 반응 전체 / 같은 결합에 대한 서로 다른 활성화 전략 / 개별 반응식 / **SynthEx 전략과 경로, 두 모델의 접근 차이** | 그림: 경로 트리·반응식, 표: `route_steps.csv` `route_alternatives.csv` `all_reactions.csv`. 전체 반응 표에는 `id`, `reaction_class_ko`, `policy_probability`, `routes`, `yieldbert_raw_percent`, `drfp_raw_percent`, `drfp_tree_std_pp`, `yieldbert_applicable`, `drfp_applicable` 열만 넣는다. 반응물과 생성물 이름은 같은 절의 반응식 그림에 있으므로 표에서 뺀다 |"))

EDITS.append((
"보고서 첫 줄은 `# 이매티닙(Imatinib) 합성 경로·조건·산출율 예측 보고서` 처럼 **물질 이름이 들어간 제목**이다. 절은 그 아래 `## 1. 서론` 부터 시작한다.",
"""보고서 첫 줄은 `# 이매티닙(Imatinib) 합성 경로·조건·산출율 예측 보고서` 처럼 **물질 이름이 들어간 제목**이다. 절은 그 아래 `## 1. 서론` 부터 시작한다.

**분량은 20쪽을 넘지 않는다.** 분량을 늘리는 것은 대개 표다. 아래를 지킨다.

- **같은 수치를 두 표에 넣지 않는다.** 한 표가 다른 표를 포함하면 포함하는 쪽만 넣는다.
- 표의 열은 그 절에서 실제로 논하는 것만 남긴다. 긴 화합물 이름이 든 열은 같은 내용이 그림에 있으면 뺀다.
- 표를 넣기 전에 그 수치가 앞 절의 표에 이미 있는지 본다. 있으면 넣지 않고 앞 표를 가리킨다."""))

missing = [o for o, _ in EDITS if o not in s]
if missing:
    print("아래 문장을 찾지 못했다. 아무것도 바꾸지 않는다.\n")
    for m in missing:
        print("  -", m[:95], "...")
    sys.exit(1)

shutil.copy2(P, P + ".bak")
for o, n in EDITS:
    s = s.replace(o, n, 1)
open(P, "w", encoding="utf-8").write(s)

print("3곳 수정 완료")
print(f"원문 백업 : {P}.bak")
print("""
바뀐 내용
  - 5절 : 조건 표를 conditions_model_compare.csv 하나로 (표 3개 -> 1개)
  - 4절 : 전체 반응 표에서 반응물·생성물 이름 열 제외
  - 보고서 구성 : 20쪽 제한과 표 중복 금지 규칙 추가

예상 분량  24쪽 -> 18쪽 안팎""")
