# -*- coding: utf-8 -*-
"""
ASKCOS 실행 여부 모순을 고치고, 같은 종류의 모순을 기계로 잡게 한다.

  문제 1 — 보고서가 스스로 모순된다
    summary.json 과 model_versions.json 의 models 항목에 ASKCOS 가
    executed=false 로 남아 있었다. 5절에는 ASKCOS 결과 27건이 실려 있는데
    1절·3절·7절에는 "실행하지 않음" 이라고 적혔다.
    conditions 와 askcos_run 만 고치고 models 를 빠뜨린 탓이다.

  문제 2 — 같은 표가 여러 번 들어가 22쪽이 되었다
    모델 표가 3절·7절·9절에 세 번, 전체 반응 표가 4절·6절에 두 번 나온다.

  고치는 내용
    1) summary.json, model_versions.json 의 ASKCOS executed 를 true 로 고치고
       note 를 실제 실행 기록으로 바꾼다
    2) SKILL.md : 4절 표는 경로 관련 열만, 6절 표는 수율 관련 열만,
       7절에는 모델 표를 넣지 않는다
    3) check_text.py : models 의 executed 와 보고서 문장이 어긋나면 지적한다

  바꾸기 전 원문을 각각 .bak 으로 남긴다.
"""
import json, os, re, sys, shutil

NOTE = ("x86_64 리눅스(GitHub Codespaces)에서 실행했다. 반응 9건 전부에 대해 "
        "상위 3개 조건과 온도를 받았다. Apple Silicon 에서는 TensorFlow 가 요구하는 "
        "AVX 명령어를 에뮬레이션 계층이 제공하지 않아 추론이 기동하지 않았다.")
KEY = "ASKCOS context_recommender"

# ------------------------------------------------------------------ 1) 자료
changed = []
for p, top in (("results/imatinib/summary.json", None),
               ("results/imatinib/raw/model_versions.json", "models")):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
    d = json.load(open(p, encoding="utf-8"))
    models = d["models"] if top is None else d[top]
    if KEY not in models:
        sys.exit(f"{p} 에 '{KEY}' 항목이 없다.")
    if models[KEY].get("executed") is True:
        print(f"{p} : 이미 executed=true")
        continue
    shutil.copy2(p, p + ".bak")
    models[KEY]["executed"] = True
    models[KEY]["note"] = NOTE
    models[KEY]["environment"] = "x86_64 리눅스 (GitHub Codespaces)"
    models[KEY]["endpoint"] = "POST /api/v1/condition"
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    changed.append(p)
    print(f"{p} : executed=false -> true")

# ------------------------------------------------------------------ 2) SKILL
S = "skill/synthesis-report/SKILL.md"
s = open(S, encoding="utf-8").read()
EDITS = [
 ("전체 반응 표에는 `id`, `reaction_class_ko`, `policy_probability`, `routes`, `yieldbert_raw_percent`, `drfp_raw_percent`, `drfp_tree_std_pp`, `yieldbert_applicable`, `drfp_applicable` 열만 넣는다. 반응물과 생성물 이름은 같은 절의 반응식 그림에 있으므로 표에서 뺀다",
  "전체 반응 표에는 `id`, `reaction_class_ko`, `policy_probability`, `routes` 열만 넣는다. 반응물과 생성물 이름은 같은 절의 반응식 그림에 있으므로 뺀다. 수율 관련 열은 6절 표에만 넣는다"),
 ("| 6. 산출율 예측 결과 | 두 모델의 원시 출력, 적용 판정과 이유, 보고 수율, 대조군 검증. **전체 9건의 원시 출력(`all_reactions.csv`)이 어느 범위에 분포하는지 실제 값으로 쓴다**",
  "| 6. 산출율 예측 결과 | 두 모델의 원시 출력, 적용 판정과 이유, 보고 수율, 대조군 검증. **전체 9건의 원시 출력(`all_reactions.csv`)이 어느 범위에 분포하는지 실제 값으로 쓴다**. 원시 출력 표에는 `id`, `reaction_class_ko`와 수율 관련 열만 넣는다. 4절 표에 있는 `policy_probability`, `routes` 는 넣지 않는다"),
 ("| 7. 종합 및 고찰 | 채택 경로의 단계별 조건과 수율을 모아 정리하고 채택 기준을 쓴다 | 표 |",
  "| 7. 종합 및 고찰 | 채택 경로의 단계별 조건과 수율을 모아 정리하고 채택 기준을 쓴다. **모델 목록 표를 다시 넣지 않는다.** 모델 정보는 3절과 9절에 이미 있다 | 표 |"),
 ("| 3. 방법 | 모델 여섯과 실행 여부, 입력·출력 형식 | |",
  "| 3. 방법 | 모델 여섯과 실행 여부, 입력·출력 형식. 저장소 주소는 9절에만 쓴다 | |"),
]
miss = [o for o, _ in EDITS if o not in s]
if miss:
    print("\nSKILL.md 에서 찾지 못한 문장:")
    for m in miss: print("  -", m[:90])
    if len(miss) == len(EDITS):
        sys.exit("아무것도 바꾸지 않는다.")
shutil.copy2(S, S + ".bak")
for o, n in EDITS:
    if o in s: s = s.replace(o, n, 1)
ANCHOR = "24. `tables/conditions_model_compare.csv`에서 두 모델 값이 모두 있는 반응은 5절에서 나란히 비교했다."
if ANCHOR in s and "25. `summary.json`의 `models`" not in s:
    s = s.replace(ANCHOR, ANCHOR + "\n25. `summary.json`의 `models`에서 `executed`가 참인 모델을 보고서에서 \"실행하지 않음\"으로 쓴 곳이 없다. 반대도 같다.\n26. 같은 표를 두 절에 넣지 않았다. 모델 목록 표는 3절과 9절에만, 전체 반응 표는 4절과 6절에 서로 다른 열로 한 번씩 있다.", 1)
open(S, "w", encoding="utf-8").write(s)
print(f"\nSKILL.md 수정 완료 ({len(EDITS)-len(miss)}곳 + 검산 규칙 2개)")

# ------------------------------------------------------------------ 3) 검사기
C = "skill/synthesis-report/scripts/check_text.py"
c = open(C, encoding="utf-8").read()
if "executed_mismatch" in c:
    print("check_text.py 는 이미 수정되어 있다.")
else:
    FUNC = '''

NOT_RUN = re.compile(r"(실행하지\\s*않|실행되지\\s*않|미실행|실행을\\s*완료하지\\s*못"
                     r"|추론을\\s*수행하지\\s*못|실행하지\\s*못|수행하지\\s*못)")

def executed_mismatch(lines, res_dir):
    """summary.json 의 models.executed 와 보고서 문장이 어긋나는 곳을 찾는다.

    "실행하지 않았다" 같은 표현 바로 앞에 있는 모델 이름을 그 문장의 주어로 본다.
    한 줄에 여러 모델이 나열될 수 있으므로 가장 가까운 이름만 본다.
    """
    p = Path(res_dir) / "summary.json"
    if not p.exists():
        return []
    try:
        models = json.loads(p.read_text(encoding="utf-8")).get("models", {})
    except Exception:
        return []
    # 이름 -> executed. 괄호 앞 짧은 이름도 같이 넣는다.
    flags = {}
    for name, info in models.items():
        short = name.split("(")[0].strip()
        for n in {name, short, short.split()[0]}:
            if len(n) >= 4:
                flags[n] = bool(info.get("executed"))
    out = []
    for no, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("|") and NOT_RUN.search(line):
            # 표 행은 첫 칸을 그 행의 주어로 본다
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            subject = cells[0] if cells else ""
            hit = None
            for n, ex in flags.items():
                if n in subject:
                    if hit is None or len(n) > len(hit):
                        hit = n
            if hit:
                if flags[hit]:
                    out.append((no, "실행 여부 모순",
                                f"{hit} 는 executed=true 인데 표에 실행하지 않았다고 적혔다"))
                continue
        for m in NOT_RUN.finditer(line):
            head = line[:m.start()]
            best, bestpos = None, -1
            for n, ex in flags.items():
                i = head.rfind(n)
                if i > bestpos:
                    best, bestpos = n, i
            if best is None or bestpos < 0:
                continue
            if m.start() - (bestpos + len(best)) > 80:
                continue          # 너무 멀면 다른 문장이다
            if flags[best]:
                out.append((no, "실행 여부 모순",
                            f"{best} 는 executed=true 인데 실행하지 않았다고 적혔다"))
            break
    return out
'''
    c = c.replace("\ndef main():", FUNC + "\ndef main():", 1)
    c = c.replace("    lines = args.report.read_text(encoding=\"utf-8\").splitlines()\n    bad = []",
                  "    lines = args.report.read_text(encoding=\"utf-8\").splitlines()\n"
                  "    bad = list(executed_mismatch(lines, args.dir))", 1)
    if "import json" not in c.split("def ")[0]:
        c = c.replace("import csv", "import csv\nimport json", 1)
    shutil.copy2(C, C + ".bak")
    open(C, "w", encoding="utf-8").write(c)
    print("check_text.py 에 실행 여부 모순 검사 추가")

print("\n확인")
for p in ("results/imatinib/summary.json", "results/imatinib/raw/model_versions.json"):
    d = json.load(open(p, encoding="utf-8"))
    m = d["models"] if "models" in d and isinstance(d["models"], dict) else d
    print(f"  {p:44s} ASKCOS executed = {m[KEY]['executed']}")
