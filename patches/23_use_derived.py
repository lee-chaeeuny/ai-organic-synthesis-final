# -*- coding: utf-8 -*-
"""
미리 계산한 값을 보고서 작성에 쓰도록 지침과 프롬프트를 고친다.

  22_derive.py 가 아래 셋을 계산해 두었다.
    tables/condition_agreements.csv   두 모델이 같은 순위에서 같은 성분을 낸 경우
    tables/bond_strategies.csv        같은 생성물을 만드는 서로 다른 반응 묶음
    summary.json 의 derived.applicability   모델별 적용 가능 반응 수와 번호

  지금까지 지침은 작성 모델에게 이것들을 직접 찾게 했다. 그래서 실행마다
  결과가 달라졌다. 이제 "찾아라" 를 "이 표를 옮겨라" 로 바꾼다.

  원문은 각각 .bak 으로 남긴다.
"""
import os, sys, shutil

S = "skill/synthesis-report/SKILL.md"
G = "skill/synthesis-report/scripts/generate_report.py"
for p in (S, G):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")

# ------------------------------------------------------------------ SKILL
s = open(S, encoding="utf-8").read()
E = [
 # 4절
 ("**`### 같은 결합에 대한 서로 다른 활성화 전략` 소제목 필수** (중심 결합을 만드는 서로 다른 반응들을 `all_reactions.csv`에서 묶어 설명한다)",
  "**`### 같은 결합에 대한 서로 다른 활성화 전략` 소제목 필수.** 묶음은 `tables/bond_strategies.csv` 에 이미 계산되어 있다. **직접 찾지 말고 그 표의 묶음을 전부 소개한다.** 같은 생성물을 만드는 반응이 여러 건이면 한 묶음이고, 각 묶음에서 반응 번호와 반응 유형이 어떻게 다른지 쓴다"),
 # 5절
 ("`conditions_model_compare.csv`에서 두 모델이 **같은 순위에서 같은 성분을 낸 반응을 모두** 찾아 적는다. 한 건만 적지 않는다.",
  "두 모델이 같은 순위에서 같은 성분을 낸 경우는 `tables/condition_agreements.csv` 에 **전부 모아 두었다.** 직접 찾지 말고 그 표를 보고 쓴다. 반응 번호가 여러 개면 여러 개를 다 쓴다."),
]
miss = [o for o, _ in E if o not in s]
for o, n in E:
    if o in s:
        s = s.replace(o, n, 1)

# 자료 목록에 새 표를 알린다
ANCH = "# 보고서 구성"
ADD = """# 미리 계산해 둔 값

아래는 스크립트가 표로 만들어 둔 것이다. **직접 세거나 찾지 말고 이 표를 쓴다.** 세어 보고 쓴 수와 표의 수가 다르면 표가 맞다.

| 파일 | 담긴 것 | 쓰는 곳 |
|---|---|---|
| `tables/condition_agreements.csv` | 두 모델이 같은 순위에서 같은 성분을 낸 경우 전부 | 5절 |
| `tables/bond_strategies.csv` | 같은 생성물을 만드는 서로 다른 반응 묶음 | 4절 활성화 전략 |
| `summary.json` 의 `derived.applicability` | 모델별 적용 가능 반응 수와 번호 | 6절 |

`derived.applicability` 는 모델마다 `count`(적용 가능 건수)와 `ids`(반응 번호), `total`(전체 반응 수)을 담는다. 6절에서 "몇 건에 적용할 수 있었고 몇 건에 적용할 수 없었다"를 쓸 때 이 값을 그대로 쓴다. `count` 가 0이 아닌 모델을 "전부 적용 불가"라고 쓰지 않는다.

"""
if "# 미리 계산해 둔 값" not in s and ANCH in s:
    s = s.replace(ANCH, ADD + ANCH, 1)

shutil.copy2(S, S + ".bak")
open(S, "w", encoding="utf-8").write(s)
print(f"SKILL.md {len(E)-len(miss)}곳 수정 + '미리 계산해 둔 값' 절 추가")
if miss:
    for m in miss: print("  찾지 못함:", m[:70])

# ------------------------------------------------------------------ 프롬프트
g = open(G, encoding="utf-8").read()
if '"derived"' in g:
    print("generate_report.py 는 이미 derived 를 넘긴다")
else:
    OLD = '        "yield_checks": summary["yields"]["checks"],'
    if OLD not in g:
        sys.exit("generate_report.py 에서 기준 줄(yield_checks)을 찾지 못했다.")
    shutil.copy2(G, G + ".bak")
    g = g.replace(OLD, OLD + '\n        "derived": summary.get("derived"),', 1)
    open(G, "w", encoding="utf-8").write(g)
    print("generate_report.py 가 derived 를 프롬프트에 싣는다")

# ------------------------------------------------------------------ 확인
import json
d = json.load(open("results/imatinib/summary.json", encoding="utf-8")).get("derived")
if not d:
    print("\n경고: summary.json 에 derived 가 없다. 22_derive.py 를 먼저 돌릴 것.")
else:
    print("\n프롬프트에 실릴 값")
    print(f"  조건 일치      {d['condition_agreement_count']}건, 반응 {d['condition_agreement_ids']}")
    for k, v in d["applicability"].items():
        print(f"  적용 가능 {k:10s} {v['count']}/{v['total']}  {v['ids']}")
    print(f"  활성화 전략 묶음 {len(d['bond_strategies'])}개")
for f in ("condition_agreements.csv", "bond_strategies.csv"):
    p = f"results/imatinib/tables/{f}"
    print(f"  {p:52s} {'있음' if os.path.exists(p) else '없음'}")
