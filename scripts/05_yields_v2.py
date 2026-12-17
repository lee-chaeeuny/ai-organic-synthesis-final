#!/usr/bin/env python
"""Yield-BERT 재실행: 조건 성분을 붙인 입력 + 학습 범위 안 대조군.

교안 W13 2.4와 예시 SKILL의 "수율 적용 판정"을 맞추기 위한 스크립트다.
이전 실행은 반응물만 넣었으나, Yield-BERT의 학습 입력은
  반응물 + Pd + 리간드 + 염기 + 첨가제 >> 생성물
이므로 조건 성분을 붙여 다시 예측한다.

세 가지를 돌린다.
  A. bare       반응물만 (이전 실행 재현)
  B. parrot     Parrot 1순위 조건 성분을 붙인 입력
  C. pd_filled  B + 학습 세트의 Pd 공급원 (진단용, 보고 수율 아님)
그리고 Dreher-Doyle 데이터의 학습에 쓰지 않은 반응으로 대조군 오차를 잰다.

실행 (yields-env):
    conda activate yields-env
    cd ~/synthesis_project/imatinib-synthesis/scripts
    python 05_yields_v2.py

출력: ../data/yields/yieldbert_route_results.json
      ../data/yields/yieldbert_controls.csv
"""
import os
import re
import csv
import sys
import json
import glob
import time
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.abspath(os.path.join(ROOT, ".."))
OUT = os.path.join(ROOT, "data", "yields")
RXNS = os.path.join(ROOT, "data", "routes", "reactions_forward.csv")
COND = os.path.join(ROOT, "data", "conditions", "imatinib_conditions.csv")
os.makedirs(OUT, exist_ok=True)

SLOTS = ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2")


def find_checkpoint(keyword="buchwald"):
    pats = os.path.join(PROJ, "rxn_yields", "trained_models", "**", "config.json")
    found = [os.path.dirname(p) for p in glob.glob(pats, recursive=True)]
    if not found:
        sys.exit("체크포인트를 찾지 못했다: rxn_yields/trained_models 아래 config.json 없음")
    hits = [p for p in found if keyword in p.lower()]
    print("찾은 체크포인트 %d개" % len(found))
    for p in found:
        print("   ", os.path.relpath(p, PROJ), "  <-- 사용" if hits and p == hits[0] else "")
    if not hits:
        sys.exit("'%s' 가 들어간 체크포인트가 없다. 위 목록에서 골라 --checkpoint 로 지정할 것." % keyword)
    return hits[0]


def load_model(path):
    try:
        from simpletransformers.classification import ClassificationModel
    except Exception as e:
        sys.exit("simpletransformers 를 불러오지 못했다: %s\nyields-env 에서 실행했는지 확인할 것." % e)
    args = {"regression": True, "num_train_epochs": 1, "overwrite_output_dir": True,
            "silent": True, "no_cache": True, "use_multiprocessing": False}
    return ClassificationModel("bert", path, num_labels=1, args=args, use_cuda=False)


def predict(model, smiles_list):
    preds, _ = model.predict(list(smiles_list))
    return [float(p) for p in preds]


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def top1_conditions():
    """반응 SMILES -> Parrot 1순위 조건 성분 SMILES 목록"""
    out = {}
    for r in read_rows(COND):
        if r.get("top-k") != "top-1":
            continue
        comps = [r[k].strip() for k in SLOTS if r.get(k, "").strip()]
        out[r["rxn_smiles"].strip()] = comps
    return out


def augment(rxn, comps):
    left, right = rxn.split(">>")
    parts = left.split(".") + [c for c in comps if c]
    return ".".join(parts) + ">>" + right


# --------------------------------------------------------------------------
def build_controls(model, n_controls):
    """Dreher-Doyle 데이터에서 학습에 쓰지 않은 반응을 골라 예측 오차를 잰다."""
    xlsx = os.path.join(PROJ, "rxn_yields", "data", "Buchwald-Hartwig",
                        "Dreher_and_Doyle_input_data.xlsx")
    if not os.path.exists(xlsx):
        print("[경고] Dreher-Doyle 파일 없음, 대조군 생략:", xlsx)
        return None, []
    try:
        import pandas as pd
    except Exception as e:
        print("[경고] pandas 없음, 대조군 생략:", e)
        return None, []
    try:
        xl = pd.ExcelFile(xlsx)
    except Exception as e:
        print("[경고] 엑셀을 열지 못함 (openpyxl 필요할 수 있음):", e)
        print("       pip install openpyxl 후 다시 실행하면 대조군이 들어간다.")
        return None, []

    sheet = "FullCV_01" if "FullCV_01" in xl.sheet_names else xl.sheet_names[0]
    df = xl.parse(sheet)
    print("대조군 시트: %s  (%d행)  열: %s" % (sheet, len(df), ", ".join(map(str, df.columns))))

    try:
        from rxn_yields.data import generate_buchwald_hartwig_rxns
    except Exception as e:
        print("[경고] generate_buchwald_hartwig_rxns 를 불러오지 못함, 대조군 생략:", e)
        return None, []

    rxns = generate_buchwald_hartwig_rxns(df)
    ycol = "Output" if "Output" in df.columns else df.columns[-1]
    ytrue = [float(v) for v in df[ycol].tolist()]

    m = re.search(r"split_(\d+)", CKPT)
    split = int(m.group(1)) if m else int(len(rxns) * 0.7)
    held = list(range(split, len(rxns)))
    if not held:
        print("[경고] 학습에 쓰지 않은 행이 없다. 대조군 생략")
        return rxns, []
    print("학습 분할 지점 %d → 학습에 쓰지 않은 반응 %d건 중 %d건 사용"
          % (split, len(held), min(n_controls, len(held))))

    # 수율 범위를 고르게 덮도록 실측값 순으로 등간격 추출
    held.sort(key=lambda i: ytrue[i])
    step = max(1, len(held) // n_controls)
    pick = held[::step][:n_controls]

    preds = predict(model, [rxns[i] for i in pick])
    controls = []
    for i, raw in zip(pick, preds):
        p = raw * 100.0
        controls.append({"row_index": int(i), "true_yield_percent": round(ytrue[i], 2),
                         "predicted_yield_percent": round(p, 2),
                         "absolute_error_percentage_points": round(abs(p - ytrue[i]), 2)})
    return rxns, controls


def rank_flips(controls):
    flips = []
    for i in range(len(controls)):
        for j in range(i + 1, len(controls)):
            a, b = controls[i], controls[j]
            if (a["true_yield_percent"] - b["true_yield_percent"]) * \
               (a["predicted_yield_percent"] - b["predicted_yield_percent"]) < 0:
                flips.append([a["row_index"], b["row_index"]])
    return flips


# --------------------------------------------------------------------------
# 반응 유형이 Buchwald-Hartwig 인지 (조건표의 반응유형 열을 쓴다)
def reaction_classes():
    path = os.path.join(ROOT, "data", "conditions", "conditions_named.csv")
    out = {}
    if os.path.exists(path):
        for r in read_rows(path):
            out[r["반응번호"]] = r["반응유형"]
    return out


def main():
    global CKPT
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default=None)
    ap.add_argument("--controls", type=int, default=12)
    args = ap.parse_args()

    t0 = time.time()
    print("=" * 72)
    CKPT = args.checkpoint or find_checkpoint("buchwald")
    print("사용 체크포인트:", os.path.relpath(CKPT, PROJ))
    print("=" * 72)

    model = load_model(CKPT)

    rxn_rows = read_rows(RXNS)
    conds = top1_conditions()
    classes = reaction_classes()

    bare = [r["reaction_smiles"] for r in rxn_rows]
    parrot, missing_cond = [], []
    for r in rxn_rows:
        c = conds.get(r["reaction_smiles"])
        if c is None:
            # Parrot 입력은 반응물 순서가 다를 수 있어 생성물로 다시 찾는다
            prod = r["reaction_smiles"].split(">>")[1]
            cand = [v for k, v in conds.items() if k.split(">>")[1] == prod
                    and set(k.split(">>")[0].split(".")) == set(r["reactants"].split("."))]
            c = cand[0] if cand else []
            if not cand:
                missing_cond.append(r["rxn_id"])
        parrot.append(augment(r["reaction_smiles"], c))
    if missing_cond:
        print("[경고] 조건을 찾지 못한 반응:", ", ".join(missing_cond))

    print("\nA. 반응물만 예측 중 ...")
    pa = predict(model, bare)
    print("B. Parrot 조건을 붙여 예측 중 ...")
    pb = predict(model, parrot)

    print("\nC. 대조군 준비 중 ...")
    ctrl_rxns, controls = build_controls(model, args.controls)

    # 학습 세트 고정 성분(모든 대조 반응에 공통) 중 Pd 가 든 것
    pd_source = None
    if ctrl_rxns:
        sets = [set(r.split(">>")[0].split(".")) for r in ctrl_rxns[:200]]
        common = set.intersection(*sets) if sets else set()
        pds = [s for s in common if "Pd" in s]
        pd_source = pds[0] if pds else None
        print("학습 세트 고정 성분 %d개, Pd 공급원: %s" % (len(common), pd_source or "찾지 못함"))

    pc = None
    if pd_source:
        print("D. Pd 공급원을 채워 진단 예측 중 ...")
        pc = predict(model, [augment(s, [pd_source]) for s in parrot])

    # ---- 적용 판정 ----
    results = []
    for i, r in enumerate(rxn_rows):
        rid = r["rxn_id"]
        klass = classes.get(rid, "")
        in_domain = "buchwald" in klass.lower()
        has_cond = bool(conds.get(r["reaction_smiles"]) or parrot[i] != bare[i])
        missing = []
        if not in_domain:
            missing.append("학습 반응군(Buchwald-Hartwig C-N 커플링) 밖")
        if pd_source and "Pd" not in parrot[i]:
            missing.append("Pd 공급원이 조건 예측에 없음")
        if not has_cond:
            missing.append("조건 성분 없음")
        applicable = in_domain and has_cond and not missing

        if applicable:
            reason = "반응 유형과 입력 구성이 모두 학습 범위와 같다."
        else:
            reason = "적용 불가: " + " / ".join(missing)

        row = {
            "unique_step_id": rid,
            "reaction_class": klass,
            "reaction_class_in_training_domain": in_domain,
            "input_includes_condition_components": has_cond,
            "missing_training_input_components": missing,
            "applicable_as_yield_prediction": applicable,
            "applicability_reason": reason,
            "reaction_smiles_bare": bare[i],
            "reaction_smiles_condition_augmented": parrot[i],
            "raw_model_output_percent": round(pb[i] * 100, 2),
            "diagnostics": {
                "bare_input_percent": round(pa[i] * 100, 2),
                "condition_augmented_percent": round(pb[i] * 100, 2),
                "pd_filled_percent": round(pc[i] * 100, 2) if pc else None,
            },
        }
        results.append(row)

    payload = {
        "model": "Yield-BERT (rxn_yields)",
        "repository": "https://github.com/rxn4chemistry/rxn_yields",
        "checkpoint": os.path.relpath(CKPT, PROJ),
        "training_reaction_class": "Buchwald-Hartwig C-N coupling (Dreher & Doyle)",
        "training_input_format": "반응물 + Pd + 리간드 + 염기 + 첨가제 >> 생성물",
        "condition_source": "Parrot top-1 (ASKCOS 미수행)",
        "pd_source_from_training_set": pd_source,
        "route_step_results": results,
        "held_out_in_domain_controls": controls,
        "control_rank_flips": rank_flips(controls),
        "route_ranking_permitted": False,
        "notes": [
            "단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 만들지 않는다.",
            "pd_filled_percent 는 학습 입력 형식을 채웠을 때의 진단값이며 보고 수율이 아니다.",
        ],
        "elapsed_sec": round(time.time() - t0, 1),
    }
    out_json = os.path.join(OUT, "yieldbert_route_results.json")
    json.dump(payload, open(out_json, "w"), ensure_ascii=False, indent=2)

    if controls:
        with open(os.path.join(OUT, "yieldbert_controls.csv"), "w", newline="",
                  encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(["row_index", "true_yield_percent", "predicted_yield_percent",
                        "absolute_error_percentage_points"])
            for c in controls:
                w.writerow([c["row_index"], c["true_yield_percent"],
                            c["predicted_yield_percent"],
                            c["absolute_error_percentage_points"]])

    # ---- 화면 요약 ----
    print("\n" + "=" * 72)
    print("%-8s %-28s %7s %7s %7s  %s" %
          ("반응", "유형", "반응물", "+조건", "+Pd", "적용"))
    for r in results:
        d = r["diagnostics"]
        print("%-8s %-28s %7.1f %7.1f %7s  %s" %
              (r["unique_step_id"], r["reaction_class"][:28], d["bare_input_percent"],
               d["condition_augmented_percent"],
               ("%.1f" % d["pd_filled_percent"]) if d["pd_filled_percent"] is not None else "-",
               "O" if r["applicable_as_yield_prediction"] else "X"))
    if controls:
        mae = sum(c["absolute_error_percentage_points"] for c in controls) / len(controls)
        print("\n대조군 %d건  평균 절대 오차 %.2f %%p  순위 뒤바뀜 %d쌍"
              % (len(controls), mae, len(payload["control_rank_flips"])))
    print("=" * 72)
    print("저장:", out_json)
    n_ok = sum(1 for r in results if r["applicable_as_yield_prediction"])
    print("보고 가능한 수율: %d건 / %d건" % (n_ok, len(results)))


if __name__ == "__main__":
    main()
