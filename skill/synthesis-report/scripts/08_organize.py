#!/usr/bin/env python
"""저장소를 기말 프로젝트 예시 제출물의 구조로 재배치한다.

바뀌는 모양
    results/imatinib/   input.json  names.json  step_notes.md  failures.md
                        raw/        모델 원본 출력 (만든 뒤 고치지 않는다)
                        summary.json, tables/   collect_results.py 가 만든다
    report/             report.md  figures/
    skill/synthesis-report/  SKILL.md  scripts/

원본 data/ 는 지우지 않고 복사한다. 되돌리고 싶으면 results/ 와 report/ 를 지우면 된다.

실행 (rxn-env):
    conda activate rxn-env
    cd ~/synthesis_project/imatinib-synthesis/scripts
    python 08_organize.py
"""
import os
import re
import csv
import sys
import json
import time
import shutil
import argparse
import platform

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.abspath(os.path.join(ROOT, ".."))
D = os.path.join(ROOT, "data")
RES = os.path.join(ROOT, "results", "imatinib")
RAW = os.path.join(RES, "raw")
REP = os.path.join(ROOT, "report")
FIG = os.path.join(REP, "figures")
SKILL = os.path.join(ROOT, "skill", "synthesis-report")
SSCR = os.path.join(SKILL, "scripts")

TARGET_NAME = "이매티닙"
TARGET_EN = "imatinib"


def read_rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def copy(src, dst):
    if not os.path.exists(src):
        print("   없음, 건너뜀:", os.path.relpath(src, ROOT))
        return False
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)
    print("   %s  ->  %s" % (os.path.relpath(src, ROOT), os.path.relpath(dst, ROOT)))
    return True


def formula_diff(reaction_smiles):
    """반응물 합과 생성물의 조성 차이(이탈 조각)를 계산한다. 코드로 확인한 사실만 남긴다."""
    from rdkit import Chem, RDLogger
    from rdkit.Chem.rdMolDescriptors import CalcMolFormula
    RDLogger.DisableLog("rdApp.*")
    left, right = reaction_smiles.split(">>")

    def counts(smis):
        tot = {}
        for s in smis:
            m = Chem.MolFromSmiles(s)
            if m is None:
                return None
            m = Chem.AddHs(m)
            for a in m.GetAtoms():
                tot[a.GetSymbol()] = tot.get(a.GetSymbol(), 0) + 1
        return tot

    lc, rc = counts(left.split(".")), counts(right.split("."))
    if lc is None or rc is None:
        return None, None, None
    diff = {}
    for k in set(lc) | set(rc):
        d = lc.get(k, 0) - rc.get(k, 0)
        if d:
            diff[k] = d
    prod = Chem.MolFromSmiles(right)
    return (CalcMolFormula(prod) if prod else None,
            "".join("%s%d" % (k, v) for k, v in sorted(diff.items()) if v > 0) or "없음",
            all(v >= 0 for v in diff.values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--route", type=int, default=0, help="채택할 경로 번호")
    args = ap.parse_args()

    for p in (RES, RAW, REP, FIG, SKILL, SSCR):
        os.makedirs(p, exist_ok=True)

    print("=" * 72)
    print("1. 모델 원본 출력을 raw/ 로 복사")
    pairs = [
        ("routes/routes_summary.csv", "aizynth_routes_summary.csv"),
        ("routes/routes_detail.csv", "aizynth_routes_detail.csv"),
        ("routes/reactions.csv", "aizynth_reactions_retro.csv"),
        ("routes/reactions_forward.csv", "aizynth_reactions_forward.csv"),
        ("routes/imatinib.json.gz", "aizynth_route.json.gz"),
        ("routes/synthex_imatinib/manifest.json", "synthex_manifest.json"),
        ("routes/synthex_imatinib/strategies.json", "synthex_strategies.json"),
        ("conditions/imatinib_reactions.txt", "parrot_input.txt"),
        ("conditions/imatinib_conditions.csv", "parrot_raw.csv"),
        ("conditions/conditions_named.csv", "parrot_top3_named.csv"),
        ("yields/yieldbert_route_results.json", "yieldbert_route_results.json"),
        ("yields/yieldbert_controls.csv", "yieldbert_controls.csv"),
        ("yields/drfp_route_results.json", "drfp_route_results.json"),
        ("yields/drfp_heldout_metrics.json", "drfp_heldout_metrics.json"),
    ]
    for src, dst in pairs:
        copy(os.path.join(D, src), os.path.join(RAW, dst))

    # 폐기한 옛 수율 파일은 복사하지 않는다 — 들어가면 보고서가 틀린 값을 집는다
    old = os.path.join(D, "yields", "yields_predicted.csv")
    if os.path.exists(old):
        shutil.move(old, os.path.join(D, "yields", "_DISCARDED_yields_predicted.csv"))
        print("   폐기: yields_predicted.csv (토크나이저·역변환 오류본)")

    print("\n2. 그림을 report/figures/ 로 복사")
    src_fig = os.path.join(D, "figures")
    n = 0
    if os.path.isdir(src_fig):
        for f in sorted(os.listdir(src_fig)):
            if f.lower().endswith((".png", ".jpg", ".svg")):
                shutil.copy2(os.path.join(src_fig, f), os.path.join(FIG, f))
                n += 1
    print("   그림 %d장" % n)

    print("\n3. 이름·선정 근거")
    copy(os.path.join(D, "names.json"), os.path.join(RES, "names.json"))
    copy(os.path.join(D, "targets", "TARGET_SELECTION.md"),
         os.path.join(RES, "target_selection.md"))

    print("\n4. input.json")
    smi = open(os.path.join(D, "targets", "imatinib.smi"), encoding="utf-8").read().strip()
    json.dump({"name": TARGET_EN, "name_ko": TARGET_NAME, "smiles": smi,
               "selection_note_file": "target_selection.md"},
              open(os.path.join(RES, "input.json"), "w"), ensure_ascii=False, indent=2)
    print("   대상:", TARGET_NAME)

    print("\n5. route_reactions.json — 채택 경로 %d" % args.route)
    summ = read_rows(os.path.join(D, "routes", "routes_summary.csv"))
    fwd = read_rows(os.path.join(D, "routes", "reactions_forward.csv"))
    chosen = [r for r in fwd if int(r["route_id"]) == args.route]
    if not chosen:
        sys.exit("경로 %d 의 반응을 찾지 못했다." % args.route)
    # 정방향 순서: 목표 생성물을 내는 반응이 마지막
    # 정방향 순서 세우기: 생성물이 다른 반응의 반응물로 쓰이지 않는 반응이 마지막 단계다.
    steps, rest = [], list(chosen)
    while rest:
        last = None
        for r in rest:
            if not any(r["product"] in o["reactants"].split(".") for o in rest if o is not r):
                last = r
                break
        if last is None:
            sys.exit("경로의 단계 순서를 세우지 못했다 (순환 참조).")
        rest.remove(last)
        steps.insert(0, last)
    # 검증: 마지막 단계가 목표물을 내고, 모든 반응물이 재고 전구체이거나 앞 단계 생성물인가
    from rdkit import Chem
    canon = lambda x: Chem.MolToSmiles(Chem.MolFromSmiles(x))
    precursors = set()
    for row in summ:
        if int(row["route_id"]) == args.route:
            precursors = {canon(x.strip()) for x in row["precursors"].split(".") if x.strip()}
            break
    made, problems = set(), []
    for r in steps:
        for x in r["reactants"].split("."):
            if canon(x) not in precursors and canon(x) not in made:
                problems.append("%s 의 반응물 %s 가 재고 전구체도, 앞 단계 생성물도 아니다" % (r["rxn_id"], x))
        made.add(canon(r["product"]))
    if canon(steps[-1]["product"]) != canon(smi):
        problems.append("마지막 단계의 생성물이 목표물이 아니다")
    if problems:
        print("\n   [경고] 경로 %d 는 단계가 이어지지 않는다:" % args.route)
        for q in problems:
            print("     -", q)
        print("   반응이 경로별로 중복 제거되어 공유 단계가 다른 경로에 붙어 있을 수 있다.")
        print("   --route 로 다른 번호를 지정할 것. 이어지는 경로: ", end="")
        ok = []
        for rid in sorted({int(x["route_id"]) for x in fwd}):
            ch = [x for x in fwd if int(x["route_id"]) == rid]
            st, rs = [], list(ch)
            while rs:
                lastr = next((x for x in rs if not any(
                    x["product"] in o["reactants"].split(".") for o in rs if o is not x)), None)
                if lastr is None:
                    break
                rs.remove(lastr); st.insert(0, lastr)
            if st and canon(st[-1]["product"]) == canon(smi):
                ok.append(rid)
        print(", ".join(map(str, ok)) or "없음")
        sys.exit(1)
    print("   검증 통과: %d단계, 목표물까지 이어짐" % len(steps))

    out_steps = []
    for i, r in enumerate(steps, 1):
        f, lost, balanced = formula_diff(r["reaction_smiles"])
        out_steps.append({
            "forward_step": i,
            "unique_reaction_id": r["rxn_id"],
            "forward_reaction_smiles": r["reaction_smiles"],
            "reactants": r["reactants"].split("."),
            "product": r["product"],
            "policy_probability": float(r["policy_probability"]),
            "product_formula": f,
            "atoms_lost_from_reactants": lost,
            "atom_balance_ok": balanced,
        })
        print("   %d단계 %s  정책확률 %.4f  이탈 조성 %s"
              % (i, r["rxn_id"], float(r["policy_probability"]), lost))
    json.dump(out_steps, open(os.path.join(RAW, "route_reactions.json"), "w"),
              ensure_ascii=False, indent=2)

    print("\n6. step_notes.md — 코드로 확인한 내용만")
    named = {}
    npath = os.path.join(D, "names.json")
    if os.path.exists(npath):
        nd = json.load(open(npath, encoding="utf-8"))
        named = {k: (v.get("ko") or k) for k, v in nd.get("compounds", {}).items()}
    cls = {r["반응번호"]: r["반응유형"]
           for r in read_rows(os.path.join(D, "conditions", "conditions_named.csv"))}
    lines = ["# 단계별 확인 기록", "",
             "구조 해석, 조성 수지, 반응 유형 분류만 적는다. 확인하지 못한 내용은 '미확인'으로 둔다.", ""]
    for s in out_steps:
        lines += [
            "## %d단계 — %s" % (s["forward_step"], s["unique_reaction_id"]),
            "",
            "- 반응 유형: %s" % cls.get(s["unique_reaction_id"], "미확인"),
            "- 반응물: %s" % " + ".join(named.get(x, x) for x in s["reactants"]),
            "- 생성물: %s (%s)" % (named.get(s["product"], s["product"]), s["product_formula"]),
            "- 반응물에서 빠지는 원자 조성: %s" % s["atoms_lost_from_reactants"],
            "- 원자 수지: %s" % ("반응물 ≥ 생성물로 일관" if s["atom_balance_ok"] else "불일치 — 확인 필요"),
            "- 정책 확률: %.4f (탐색 우선순위이며 수율이 아니다)" % s["policy_probability"],
            "- 입체화학: 미확인",
            "",
        ]
    open(os.path.join(RES, "step_notes.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("   %d단계 기록" % len(out_steps))

    print("\n7. model_versions.json")
    try:
        import rdkit
        rdv = rdkit.__version__
    except Exception:
        rdv = "미확인"
    models = {
        "AiZynthFinder": {"role": "합성 경로",
                          "repository": "https://github.com/MolecularAI/aizynthfinder",
                          "version": "4.4.1", "policy": "uspto", "stock": "zinc",
                          "executed": True},
        "SynthEx": {"role": "합성 경로",
                    "repository": "https://github.com/schwallergroup/synthex/tree/submission",
                    "version": "submission 브랜치", "llm": "Gemini",
                    "executed": True,
                    "note": "경로 3건 생성. analyses 단계는 LLM 호출 한도로 미완료."},
        "ASKCOS context_recommender": {"role": "합성 조건",
                                       "repository": "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
                                       "version": "1.0-cpu 이미지", "executed": False,
                                       "note": "이미지 빌드와 모델 내려받기까지 완료. "
                                               "Rosetta 2 에뮬레이션에서 AVX 명령어를 쓸 수 없어 "
                                               "TensorFlow 추론이 기동하지 않았다."},
        "Parrot": {"role": "합성 조건", "repository": "https://github.com/wangxr0526/Parrot",
                   "config": "config_inference_use_uspto.yaml", "executed": True,
                   "note": "공개 USPTO 설정은 온도를 예측하지 않는다."},
        "Yield-BERT (rxn_yields)": {"role": "산출율(수율)",
                                    "repository": "https://github.com/rxn4chemistry/rxn_yields",
                                    "checkpoint": "buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10",
                                    "model_class": "rxn_yields.core.SmilesClassificationModel",
                                    "executed": True},
        "DRFP + RandomForest": {"role": "산출율(수율)",
                                "repository": "https://github.com/reymond-group/drfp",
                                "fingerprint": "2048 bit, radius 3, rings",
                                "regressor": "sklearn RandomForestRegressor(1000)",
                                "training_data": "AstraZeneca ELN (data/az)",
                                "executed": True},
    }
    env = {"python": platform.python_version(), "platform": platform.platform(),
           "rdkit": rdv, "generated_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    json.dump({"models": models, "environment": env},
              open(os.path.join(RAW, "model_versions.json"), "w"),
              ensure_ascii=False, indent=2)
    print("   모델 6종 기록 (실행 5 / 미실행 1)")

    print("\n8. failures.md")
    fail = """# 실행 실패와 중단 기록

## ASKCOS context_recommender — 미실행
- 중단 단계: 컨테이너 기동 후 추론 요청
- 증상: 컨테이너는 Up 이지만 서비스가 응답하지 않는다.
- 로그: `The TensorFlow library was compiled to use AVX instructions, but these aren't available on your machine.`
- 원인: Apple Silicon 에서 linux/amd64 이미지를 Rosetta 2 로 돌리는 환경은 AVX 명령어를 제공하지 않는다.
- 대체하지 않았다. 조건 예측은 Parrot 결과만 쓴다.
- 영향: 반응 온도를 예측하는 모델이 없다. Parrot 의 공개 USPTO 설정은 온도를 내지 않는다.

## SynthEx — 부분 실행
- 완료: 전략 생성, 경로 3건 구성, Critic 검토
- 중단 단계: analyses
- 원인: LLM 제공자의 하루 호출 한도 초과
- 생성된 경로는 그대로 보존했다.

## Yield-BERT — 초기 실행 폐기
- 증상: 학습 범위 안 대조군 12건에서 평균 절대 오차 51.32 %p, 순위 뒤바뀜 30/66쌍
- 원인: 일반 BERT 토크나이저로 불러 SMILES 가 잘못 분절되었고, 표준화 역변환을 적용하지 않았다.
- 조치: `rxn_yields.core.SmilesClassificationModel` 로 바꾸고 학습셋 평균·표준편차로 역변환했다.
- 교정 후: 학습 외 300건에서 MAE 4.14 %p, R² 0.9497, 순위 뒤바뀜 0/66쌍
- 폐기한 출력은 `data/yields/_DISCARDED_yields_predicted.csv` 로 옮겼고 보고서에 쓰지 않는다.
"""
    open(os.path.join(RES, "failures.md"), "w", encoding="utf-8").write(fail)
    print("   3건 기록")

    print("\n9. 실행 코드를 skill/synthesis-report/scripts/ 로 복사")
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py"):
            shutil.copy2(os.path.join(HERE, f), os.path.join(SSCR, f))
    print("   %d개" % len([f for f in os.listdir(SSCR) if f.endswith('.py')]))

    print("\n" + "=" * 72)
    print("재배치 완료")
    for base in (RES, REP, SKILL):
        for dirpath, _, files in os.walk(base):
            for f in sorted(files):
                print("  ", os.path.relpath(os.path.join(dirpath, f), ROOT))
    print("\n다음: collect_results.py 와 SKILL.md")


if __name__ == "__main__":
    main()
