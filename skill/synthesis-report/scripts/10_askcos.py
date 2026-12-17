# -*- coding: utf-8 -*-
"""
ASKCOS context_recommender 결과 정리

  입력 : askcos_raw.json                          (run_askcos.py 산출)
         results/imatinib/names.json              (한글 이름 사전)
         results/imatinib/tables/all_conditions_top3.csv   (Parrot 결과)
  출력 : results/imatinib/raw/askcos_raw.json
         results/imatinib/tables/askcos_top3.csv
         results/imatinib/tables/conditions_model_compare.csv
         results/imatinib/summary.json            (askcos 항목 채움)
         results/imatinib/raw/askcos_names_added.json

  역할 재분류
    API 응답의 REAGENT / SOLVENT 이름표는 모델 출력 자리 순서에 붙은 것이고
    화합물의 화학적 역할과 일치하지 않는다. 9개 반응 전부에서 용매로 알려진
    화합물(DMF, 다이클로로메탄, 톨루엔)이 REAGENT 칸에, 시약으로 알려진
    화합물(HATU, DIPEA, 트라이메틸알루미늄)이 SOLVENT 칸에 나왔다.
    따라서 이름표를 버리고 화합물 정체로 다시 분류한다. CATALYST는 그대로 둔다.
"""
import json, os, sys, re, collections

ROOT = os.path.dirname(os.path.abspath(__file__))

def find_root():
    for p in (os.getcwd(), ROOT):
        if os.path.exists(os.path.join(p, "results", "imatinib", "names.json")):
            return p
    sys.exit("저장소 최상위에서 실행할 것 (results/imatinib/names.json 을 찾지 못했다)")
R = find_root()

RAW_IN   = os.path.join(R, "askcos_raw.json")
if not os.path.exists(RAW_IN):
    RAW_IN = os.path.join(R, "results", "imatinib", "raw", "askcos_raw.json")
NAMES    = os.path.join(R, "results", "imatinib", "names.json")
PARROT   = os.path.join(R, "results", "imatinib", "tables", "all_conditions_top3.csv")
SUMMARY  = os.path.join(R, "results", "imatinib", "summary.json")
T_DIR    = os.path.join(R, "results", "imatinib", "tables")
RAW_DIR  = os.path.join(R, "results", "imatinib", "raw")

# ---------------------------------------------------------------- 이름 보강
ADD = {
 "c1ccncc1": "피리딘",
 "C[O-]": "메톡사이드 이온",
 "[Na+]": "소듐 이온",
 "[K+]": "칼륨 이온",
 "[Cs+]": "세슘 이온",
 "[H-]": "수소화 이온",
 "O=C([O-])[O-]": "탄산 이온",
 "CC(C)(C)[O-]": "tert-뷰톡사이드 이온",
 "FP(F)(F)(F)(F)F": "헥사플루오로인산 이온",
 "C[AlH3](C)C": "트라이메틸알루미늄(AlMe3)",
 "On1nnc2ccccc21": "1-하이드록시벤조트라이아졸 (HOBt)",
 "CN(C)[C+](ON1N=NC2=CC=CC=C21)N(C)C": "HBTU 양이온",
 "CN(C)C(ON1N=NC2=C1N=CC=C2)=[N+](C)C.FP(F)(F)(F)(F)F": "HATU",
 "CN(C)C(N1N=N(=O)C2=C1C=CC=N2)=[N+](C)C": "HATU (N-결합 이성질체)",
 "C1=CC2=C(C=C1)N(O[P+](N1CCCC1)(N1CCCC1)N1CCCC1)N=N2": "PyBOP 양이온",
 "O=C(C=Cc1ccccc1)C=Cc1ccccc1.[Pd]": "팔라듐-다이벤질리덴아세톤 [Pd(dba)]",
 "CC1(C)C2=C(OC3=C1C=CC=C3P(C1=CC=CC=C1)C1=CC=CC=C1)C(P(C1=CC=CC=C1)C1=CC=CC=C1)=CC=C2": "Xantphos",
}
# 이온 쌍 -> 염 이름 (구성 SMILES 집합으로 식별)
SALT = {
 frozenset(["C[O-]", "[Na+]"]): "소듐메톡사이드",
 frozenset(["[H-]", "[Na+]"]): "수소화나트륨 (NaH)",
 frozenset(["O=C([O-])[O-]", "[K+]"]): "탄산칼륨",
 frozenset(["O=C([O-])[O-]", "[Cs+]"]): "탄산세슘",
 frozenset(["CC(C)(C)[O-]", "[Na+]"]): "소듐 tert-뷰톡사이드 (NaOtBu)",
 frozenset(["CC(C)(C)[O-]", "[K+]"]): "포타슘 tert-뷰톡사이드 (KOtBu)",
 frozenset(["CN(C)[C+](ON1N=NC2=CC=CC=C21)N(C)C", "FP(F)(F)(F)(F)F"]): "HBTU",
 frozenset(["C1=CC2=C(C=C1)N(O[P+](N1CCCC1)(N1CCCC1)N1CCCC1)N=N2",
            "FP(F)(F)(F)(F)F"]): "PyBOP",
 frozenset(["CCN=C=NCCCN(C)C", "Cl"]): "EDC 염산염",
}
# 용매로 분류할 화합물
SOLVENT_SMI = {
 "CN(C)C=O": "DMF", "ClCCl": "다이클로로메탄", "ClC(Cl)Cl": "클로로포름",
 "CCOC(C)=O": "에틸 아세테이트", "Cc1ccccc1": "톨루엔", "c1ccncc1": "피리딘",
 "C1COCCO1": "1,4-다이옥산", "CO": "메탄올", "C1CCOC1": "THF", "O": "물",
 "COc1ccccc1": "아니솔", "COCCOC": "1,2-다이메톡시에탄 (DME)",
 "COCCO": "2-메톡시에탄올", "CC(C)O": "아이소프로판올", "CCCCO": "1-뷰탄올",
 "ClCCCl": "1,2-다이클로로에탄",
}

names = json.load(open(NAMES, encoding="utf-8"))
compounds = names["compounds"]
def ko(smi):
    if smi in compounds: return compounds[smi]["ko"]
    if smi in ADD: return ADD[smi]
    if smi in SOLVENT_SMI: return SOLVENT_SMI[smi]
    return None

# ---------------------------------------------------------------- 읽기
raw = json.load(open(RAW_IN, encoding="utf-8"))
CLASS = {}
for line in open(os.path.join(T_DIR, "all_conditions_top3.csv"), encoding="utf-8-sig"):
    f = line.rstrip("\n").split(",")
    if f and f[0].startswith("rxn"): CLASS.setdefault(f[0], f[1])

missing = collections.Counter()
rows = []
for rid in sorted(raw):
    e = raw[rid]
    if not e["ok"]:
        rows.append(dict(id=rid, rank=0, error=e["error"])); continue
    for rank, cond in enumerate(e["result"], 1):
        comps = [a["smi_or_name"] for a in cond["agents"]
                 if a["role"] != "REACTANT" and a["smi_or_name"]]
        cat = [a["smi_or_name"] for a in cond["agents"]
               if a["role"] == "CATALYST" and a["smi_or_name"]]
        rest = [c for c in comps if c not in cat]

        # 염 묶기
        used, labels = set(), []
        for key, nm in SALT.items():
            if key <= set(rest):
                labels.append(("시약", nm)); used |= key
        for c in rest:
            if c in used: continue
            nm = ko(c)
            if nm is None: missing[c] += 1; nm = c
            labels.append(("용매" if c in SOLVENT_SMI else "시약", nm))
        for c in cat:
            nm = ko(c)
            if nm is None: missing[c] += 1; nm = c
            labels.append(("촉매", nm))

        sol = [n for k, n in labels if k == "용매"]
        rea = [n for k, n in labels if k == "시약"]
        ca  = [n for k, n in labels if k == "촉매"]
        rows.append(dict(id=rid, reaction_class_ko=CLASS.get(rid, ""), rank=rank,
                         solvent=" + ".join(sol), reagent=" + ".join(rea),
                         catalyst=" + ".join(ca),
                         temperature_c=round(cond["temperature"], 1),
                         score=round(cond["score"], 4)))

print("이름을 찾지 못한 SMILES:", dict(missing) or "없음")

# ---------------------------------------------------------------- 저장
os.makedirs(T_DIR, exist_ok=True); os.makedirs(RAW_DIR, exist_ok=True)
import csv
cols = ["id","reaction_class_ko","rank","solvent","reagent","catalyst","temperature_c","score"]
with open(os.path.join(T_DIR, "askcos_top3.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for r in rows:
        if r.get("rank"): w.writerow({c: r.get(c, "") for c in cols})
print(f"askcos_top3.csv  {sum(1 for r in rows if r.get('rank'))}행")

for r in rows[:30]:
    if r.get("rank"):
        print(f"  {r['id']} {r['rank']}위 {r['temperature_c']:6.1f}°C "
              f"점수 {r['score']:.4f}  용매[{r['solvent']}] 시약[{r['reagent']}] 촉매[{r['catalyst']}]")

# ---------------------------------------------------------------- 비교표
parrot = {}
import csv as _csv
with open(os.path.join(T_DIR, "all_conditions_top3.csv"), encoding="utf-8-sig") as f:
    for r in _csv.DictReader(f):
        parrot.setdefault(r["id"], []).append(
            dict(rank=int(r["rank"]), components=r["components"], score=float(r["score"])))

ask = {}
for r in rows:
    if r.get("rank"): ask.setdefault(r["id"], []).append(r)

cmp_cols = ["id","reaction_class_ko","rank",
            "parrot_components","parrot_score",
            "askcos_solvent","askcos_reagent","askcos_catalyst",
            "askcos_temperature_c","askcos_score"]
with open(os.path.join(T_DIR, "conditions_model_compare.csv"), "w",
          newline="", encoding="utf-8-sig") as f:
    w = _csv.DictWriter(f, fieldnames=cmp_cols); w.writeheader()
    for rid in sorted(set(parrot) | set(ask)):
        for k in range(1, 4):
            p = next((x for x in parrot.get(rid, []) if x["rank"] == k), None)
            a = next((x for x in ask.get(rid, []) if x["rank"] == k), None)
            w.writerow(dict(id=rid,
                reaction_class_ko=CLASS.get(rid, ""), rank=k,
                parrot_components=p["components"] if p else "",
                parrot_score=p["score"] if p else "",
                askcos_solvent=a["solvent"] if a else "",
                askcos_reagent=a["reagent"] if a else "",
                askcos_catalyst=a["catalyst"] if a else "",
                askcos_temperature_c=a["temperature_c"] if a else "",
                askcos_score=a["score"] if a else ""))
print("conditions_model_compare.csv 저장")

# ---------------------------------------------------------------- 겹침 집계
_ENTRY = re.compile(r",\s*(?=(?:용매|시약|촉매)\d*\s*:)")
def toks(s):
    out = set()
    for part in _ENTRY.split(s):
        for t in part.split(":")[-1].split("+"):
            t = t.strip()
            if t: out.add(t)
    return out
agree = []
for rid in sorted(set(parrot) & set(ask)):
    pset = set()
    for x in parrot[rid]: pset |= toks(x["components"])
    for a in ask[rid]:
        aset = toks(a["solvent"]) | toks(a["reagent"]) | toks(a["catalyst"])
        both = pset & aset
        if both:
            agree.append(dict(id=rid, askcos_rank=a["rank"],
                              shared=sorted(both)))
print(f"두 모델이 같은 성분을 제시한 경우 : {len(agree)}건")
for g in agree[:12]:
    print("   ", g["id"], f"ASKCOS {g['askcos_rank']}위", " / ".join(g["shared"]))

# ---------------------------------------------------------------- summary 갱신
S = json.load(open(SUMMARY, encoding="utf-8"))
note = ("API 응답의 역할 이름표는 모델 출력 자리 순서를 그대로 붙인 것이어서 "
        "화학적 역할과 일치하지 않는다. 화합물 정체를 기준으로 다시 분류했다.")
for rid, lst in ask.items():
    if rid in S.get("conditions", {}):
        S["conditions"][rid]["askcos"] = [
            dict(rank=a["rank"], solvent=a["solvent"], reagent=a["reagent"],
                 catalyst=a["catalyst"], temperature_c=a["temperature_c"],
                 score=a["score"]) for a in lst]
        S["conditions"][rid]["askcos_note"] = note
        S["conditions"][rid]["temperature_predicted"] = True
S.setdefault("askcos_run", {})
S["askcos_run"] = dict(
    executed=True,
    reactions=len(ask),
    conditions_per_reaction=3,
    environment="x86_64 리눅스 (GitHub Codespaces). 애플 실리콘에서는 "
                "TensorFlow가 요구하는 AVX 명령어를 에뮬레이션 계층이 "
                "제공하지 않아 추론이 되지 않았다.",
    endpoint="POST /api/v1/condition",
    role_label_note=note)
json.dump(S, open(SUMMARY, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("summary.json 갱신 완료")

# ---------------------------------------------------------------- 원본 이동
import shutil
dst = os.path.join(RAW_DIR, "askcos_raw.json")
if os.path.abspath(RAW_IN) != os.path.abspath(dst):
    shutil.copy2(RAW_IN, dst); print(f"원본 복사 -> {dst}")
json.dump({"added": ADD, "salts": {"+".join(sorted(k)): v for k, v in SALT.items()}},
          open(os.path.join(RAW_DIR, "askcos_names_added.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("완료")
