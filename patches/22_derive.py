# -*- coding: utf-8 -*-
"""
보고서가 '찾아내야' 했던 것들을 미리 계산해 자료에 넣는다.

  문제
    지금까지 지침은 "표를 보고 두 모델이 같은 성분을 낸 반응을 짚어라",
    "같은 결합을 만드는 서로 다른 반응을 묶어라" 처럼 작성 모델에게
    탐색을 시켰다. 그래서 실행할 때마다 찾아내는 수가 달라졌다.
    (6건 -> 1건 -> 0건)

  고치는 방법
    세 가지를 스크립트가 계산해 summary.json 의 derived 항목과 표로 남긴다.
    작성 모델은 찾지 않고 옮겨 적기만 한다.

      1. 두 모델이 같은 순위에서 같은 성분을 낸 경우
      2. 모델별 적용 가능 반응 수와 번호
      3. 같은 생성물을 만드는 서로 다른 반응 묶음 (활성화 전략)

  출력
    results/imatinib/summary.json           derived 항목 추가
    results/imatinib/tables/condition_agreements.csv
    results/imatinib/tables/bond_strategies.csv
"""
import csv, json, os, re, sys, collections

R = "results/imatinib"
T = f"{R}/tables"
for p in (f"{R}/summary.json", f"{T}/all_reactions.csv",
          f"{T}/conditions_model_compare.csv"):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")

ENTRY = re.compile(r",\s*(?=(?:용매|시약|촉매)\d*\s*:)")
def toks(s):
    out = set()
    for part in ENTRY.split(s or ""):
        for t in part.split(":")[-1].split("+"):
            t = t.strip()
            if t:
                out.add(t)
    return out

# ------------------------------------------------------------- 1) 조건 일치
agree = []
with open(f"{T}/conditions_model_compare.csv", encoding="utf-8-sig") as f:
    for r in csv.DictReader(f):
        p = toks(r.get("parrot_components"))
        a = (toks(r.get("askcos_solvent")) | toks(r.get("askcos_reagent"))
             | toks(r.get("askcos_catalyst")))
        both = sorted(p & a)
        if both:
            agree.append(dict(id=r["id"], reaction_class_ko=r.get("reaction_class_ko", ""),
                              rank=int(r["rank"]), shared=" + ".join(both)))
ids = sorted({a["id"] for a in agree})

with open(f"{T}/condition_agreements.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["id", "reaction_class_ko", "rank", "shared"])
    w.writeheader()
    w.writerows(agree)

# ------------------------------------------------------------- 2) 적용 판정
rows = list(csv.DictReader(open(f"{T}/all_reactions.csv", encoding="utf-8-sig")))
app = {}
for key, col in (("yieldbert", "yieldbert_applicable"), ("drfp", "drfp_applicable")):
    ok = [r["id"] for r in rows if str(r.get(col, "")).strip().lower() == "true"]
    app[key] = dict(count=len(ok), ids=ok, total=len(rows))

# ------------------------------------------------------------- 3) 활성화 전략
g = collections.OrderedDict()
for r in rows:
    g.setdefault(r["product"], []).append(
        dict(id=r["id"], reaction_class_ko=r["reaction_class_ko"],
             reactants=r["reactants"], policy_probability=r["policy_probability"]))
strategies = [dict(product=prod, n=len(rs), reactions=rs)
              for prod, rs in g.items() if len(rs) > 1]

with open(f"{T}/bond_strategies.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f)
    w.writerow(["product", "id", "reaction_class_ko", "reactants"])
    for s in strategies:
        for rr in s["reactions"]:
            w.writerow([s["product"], rr["id"], rr["reaction_class_ko"], rr["reactants"]])

# ------------------------------------------------------------- summary 반영
S = json.load(open(f"{R}/summary.json", encoding="utf-8"))
S["derived"] = dict(
    condition_agreements=agree,
    condition_agreement_ids=ids,
    condition_agreement_count=len(agree),
    applicability=app,
    bond_strategies=strategies,
)
json.dump(S, open(f"{R}/summary.json", "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

# ------------------------------------------------------------- 출력
print(f"1) 두 모델 조건 일치 : {len(agree)}건, 반응 {len(ids)}개 {ids}")
for a in agree:
    print(f"     {a['id']} {a['rank']}순위  {a['shared']}")
print(f"\n2) 적용 가능")
for k, v in app.items():
    print(f"     {k:10s} {v['count']}/{v['total']}건  {v['ids']}")
print(f"\n3) 같은 생성물을 만드는 서로 다른 반응 묶음 : {len(strategies)}개")
for s in strategies:
    print(f"     {s['product'][:40]:42s} {s['n']}건  "
          f"{[r['id'] for r in s['reactions']]}")
print(f"\n저장 : {T}/condition_agreements.csv")
print(f"       {T}/bond_strategies.csv")
print(f"       {R}/summary.json  (derived 항목)")
