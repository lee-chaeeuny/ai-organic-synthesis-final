#!/usr/bin/env python
"""Yield-BERT 재실행 v3 — SMILES 토크나이저 + 표준화 역변환 교정판.

v2의 두 오류를 고쳤다.
  1) 일반 ClassificationModel 대신 rxn_yields 의 SmilesClassificationModel 을 쓴다.
     (SMILES 전용 토크나이저. 일반 BERT 토크나이저는 SMILES 를 엉뚱하게 쪼갠다)
  2) 이 모델은 표준화된 수율로 학습했으므로 예측값에
     × 학습셋 표준편차 + 학습셋 평균 을 적용한다. (×100 이 아니다)

교안 W13 2.4 / 예시 SKILL 의 "수율 적용 판정"을 함께 기록한다.

실행 (yields-env):
    conda activate yields-env
    cd ~/synthesis_project/imatinib-synthesis/scripts
    python 05_yields_v3.py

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
import random
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.abspath(os.path.join(ROOT, ".."))
OUT = os.path.join(ROOT, "data", "yields")
RXNS = os.path.join(ROOT, "data", "routes", "reactions_forward.csv")
COND = os.path.join(ROOT, "data", "conditions", "imatinib_conditions.csv")
NAMED = os.path.join(ROOT, "data", "conditions", "conditions_named.csv")
BH_XLSX = os.path.join(PROJ, "rxn_yields", "data", "Buchwald-Hartwig",
                       "Dreher_and_Doyle_input_data.xlsx")
DEFAULT_CKPT = os.path.join(PROJ, "rxn_yields", "trained_models", "buchwald_hartwig",
                            "FullCV_01_split_2768", "checkpoint-1730-epoch-10")
os.makedirs(OUT, exist_ok=True)

SLOTS = ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2")


def load_model(path):
    try:
        from rxn_yields.core import SmilesClassificationModel
    except Exception as e:
        sys.exit("SmilesClassificationModel 을 불러오지 못했다: %s\n"
                 "rxn_yields 가 설치된 yields-env 에서 실행할 것." % e)
    return SmilesClassificationModel(
        "bert", path, num_labels=1,
        args={"regression": True, "silent": True, "no_cache": True,
              "use_multiprocessing": False, "overwrite_output_dir": True},
        use_cuda=False)


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def top1_conditions():
    out = {}
    for r in read_rows(COND):
        if r.get("top-k") != "top-1":
            continue
        out[r["rxn_smiles"].strip()] = [r[k].strip() for k in SLOTS if r.get(k, "").strip()]
    return out


def reaction_classes():
    out = {}
    if os.path.exists(NAMED):
        for r in read_rows(NAMED):
            out[r["반응번호"]] = r["반응유형"]
    return out


def augment(rxn, comps):
    left, right = rxn.split(">>")
    return ".".join(left.split(".") + [c for c in comps if c]) + ">>" + right


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", default=DEFAULT_CKPT)
    ap.add_argument("--sheet", default="FullCV_01")
    ap.add_argument("--n-eval", type=int, default=300,
                    help="대조군 성능 측정에 쓸 학습 외 반응 수")
    ap.add_argument("--n-table", type=int, default=12,
                    help="보고서 표에 넣을 대조 반응 수")
    args = ap.parse_args()

    ckpt = os.path.expanduser(args.checkpoint)
    if not os.path.isdir(ckpt):
        cands = [os.path.dirname(p) for p in glob.glob(
            os.path.join(PROJ, "rxn_yields", "trained_models", "**", "config.json"),
            recursive=True) if "buchwald" in p.lower()]
        sys.exit("체크포인트 없음: %s\n후보:\n  %s" % (ckpt, "\n  ".join(cands[:10])))

    m = re.search(r"split_(\d+)", ckpt)
    if not m:
        sys.exit("체크포인트 이름에서 학습 분할 지점(split_NNNN)을 읽지 못했다: " + ckpt)
    split = int(m.group(1))

    t0 = time.time()
    print("=" * 72)
    print("체크포인트 :", os.path.relpath(ckpt, PROJ))
    print("학습 분할  :", args.sheet, "앞 %d행" % split)
    print("=" * 72)

    try:
        import pandas as pd
        import numpy as np
        from rxn_yields.data import generate_buchwald_hartwig_rxns
    except Exception as e:
        sys.exit("필요한 모듈을 불러오지 못했다: %s" % e)

    df = pd.read_excel(BH_XLSX, sheet_name=args.sheet)
    rxns = generate_buchwald_hartwig_rxns(df)
    ytrue = df["Output"].astype(float).tolist()
    print("데이터 %d행, Output %.2f ~ %.2f" % (len(df), min(ytrue), max(ytrue)))

    # 학습셋 통계 — 역변환에 쓴다
    train_y = np.array(ytrue[:split], dtype=float)
    mean, std = float(train_y.mean()), float(train_y.std(ddof=1))
    print("학습셋 평균 %.4f  표준편차 %.4f  → 예측값 × 표준편차 + 평균" % (mean, std))

    model = load_model(ckpt)

    def denorm(raw):
        return [float(v) * std + mean for v in raw]

    def run(smiles):
        preds, _ = model.predict(list(smiles))
        return denorm(preds)

    # ---- 대조군: 학습에 쓰지 않은 반응 ----
    held = list(range(split, len(rxns)))
    random.Random(20261217).shuffle(held)
    ev = sorted(held[:min(args.n_eval, len(held))])
    print("\n대조군 %d건 예측 중 (1~3분) ..." % len(ev))
    ev_pred = run([rxns[i] for i in ev])
    ev_true = [ytrue[i] for i in ev]

    err = [abs(p - t) for p, t in zip(ev_pred, ev_true)]
    mae = sum(err) / len(err)
    ybar = sum(ev_true) / len(ev_true)
    ss_res = sum((p - t) ** 2 for p, t in zip(ev_pred, ev_true))
    ss_tot = sum((t - ybar) ** 2 for t in ev_true)
    r2 = 1 - ss_res / ss_tot if ss_tot else float("nan")
    base_mae = sum(abs(t - ybar) for t in ev_true) / len(ev_true)

    # 표에 넣을 12건: 실측 수율 범위를 고르게
    order = sorted(range(len(ev)), key=lambda k: ev_true[k])
    step = max(1, len(order) // args.n_table)
    pick = order[::step][:args.n_table]
    controls = [{"row_index": int(ev[k]),
                 "true_yield_percent": round(ev_true[k], 2),
                 "predicted_yield_percent": round(ev_pred[k], 2),
                 "absolute_error_percentage_points": round(abs(ev_pred[k] - ev_true[k]), 2)}
                for k in pick]
    flips = []
    for i in range(len(controls)):
        for j in range(i + 1, len(controls)):
            a, b = controls[i], controls[j]
            if (a["true_yield_percent"] - b["true_yield_percent"]) * \
               (a["predicted_yield_percent"] - b["predicted_yield_percent"]) < 0:
                flips.append([a["row_index"], b["row_index"]])

    print("대조군 MAE %.2f %%p,  R² %.4f,  평균 예측 기준 MAE %.2f %%p" % (mae, r2, base_mae))

    # 학습 세트 고정 성분 중 Pd
    sets = [set(r.split(">>")[0].split(".")) for r in rxns[:300]]
    common = set.intersection(*sets)
    pds = [s for s in common if "Pd" in s]
    pd_source = pds[0] if pds else None
    print("학습 세트 고정 성분 %d개, Pd 공급원 %s" % (len(common), "확인" if pd_source else "없음"))

    # ---- 경로 반응 ----
    rxn_rows = read_rows(RXNS)
    conds = top1_conditions()
    classes = reaction_classes()
    bare = [r["reaction_smiles"] for r in rxn_rows]
    parrot, no_cond = [], []
    for r in rxn_rows:
        c = conds.get(r["reaction_smiles"])
        if c is None:
            prod = r["reaction_smiles"].split(">>")[1]
            cand = [v for k, v in conds.items()
                    if k.split(">>")[1] == prod
                    and set(k.split(">>")[0].split(".")) == set(r["reactants"].split("."))]
            c = cand[0] if cand else []
            if not cand:
                no_cond.append(r["rxn_id"])
        parrot.append(augment(r["reaction_smiles"], c))
    if no_cond:
        print("[경고] 조건을 찾지 못한 반응:", ", ".join(no_cond))

    print("\n경로 반응 예측 중 ...")
    pa = run(bare)
    pb = run(parrot)
    pc = run([augment(s, [pd_source]) for s in parrot]) if pd_source else None

    results = []
    for i, r in enumerate(rxn_rows):
        rid = r["rxn_id"]
        klass = classes.get(rid, "")
        in_domain = "buchwald" in klass.lower()
        has_cond = parrot[i] != bare[i]
        missing = []
        if not in_domain:
            missing.append("학습 반응군(Buchwald-Hartwig C-N 커플링) 밖")
        if not has_cond:
            missing.append("조건 성분 없음")
        if pd_source and "Pd" not in parrot[i]:
            missing.append("Pd 공급원이 조건 예측에 없음")
        applicable = not missing
        results.append({
            "unique_step_id": rid,
            "reaction_class": klass,
            "reaction_class_in_training_domain": in_domain,
            "input_includes_condition_components": has_cond,
            "missing_training_input_components": missing,
            "applicable_as_yield_prediction": applicable,
            "applicability_reason": ("반응 유형과 입력 구성이 모두 학습 범위와 같다."
                                     if applicable else "적용 불가: " + " / ".join(missing)),
            "reaction_smiles_bare": bare[i],
            "reaction_smiles_condition_augmented": parrot[i],
            "raw_model_output_percent": round(pb[i], 2),
            "diagnostics": {
                "bare_input_percent": round(pa[i], 2),
                "condition_augmented_percent": round(pb[i], 2),
                "pd_filled_percent": round(pc[i], 2) if pc else None,
            },
        })

    payload = {
        "model": "Yield-BERT (rxn_yields)",
        "repository": "https://github.com/rxn4chemistry/rxn_yields",
        "model_class": "rxn_yields.core.SmilesClassificationModel",
        "checkpoint": os.path.relpath(ckpt, PROJ),
        "training_reaction_class": "Buchwald-Hartwig C-N coupling (Dreher & Doyle)",
        "training_input_format": "반응물 + Pd + 리간드 + 염기 + 첨가제 >> 생성물",
        "label_transform": {"method": "표준화 후 역변환",
                            "train_mean": round(mean, 4), "train_std": round(std, 4),
                            "train_rows": split, "sheet": args.sheet},
        "condition_source": "Parrot top-1 (ASKCOS 미수행)",
        "pd_source_from_training_set": pd_source,
        "route_step_results": results,
        "held_out_evaluation": {
            "n_reactions": len(ev),
            "mae_percentage_points": round(mae, 2),
            "r2": round(r2, 4),
            "mean_baseline_mae_percentage_points": round(base_mae, 2),
        },
        "held_out_in_domain_controls": controls,
        "control_rank_flips": flips,
        "route_ranking_permitted": False,
        "notes": [
            "단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 만들지 않는다.",
            "pd_filled_percent 는 학습 입력 형식을 채웠을 때의 진단값이며 보고 수율이 아니다.",
        ],
        "elapsed_sec": round(time.time() - t0, 1),
    }
    json.dump(payload, open(os.path.join(OUT, "yieldbert_route_results.json"), "w"),
              ensure_ascii=False, indent=2)
    with open(os.path.join(OUT, "yieldbert_controls.csv"), "w", newline="",
              encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["row_index", "true_yield_percent", "predicted_yield_percent",
                    "absolute_error_percentage_points"])
        for c in controls:
            w.writerow([c["row_index"], c["true_yield_percent"],
                        c["predicted_yield_percent"],
                        c["absolute_error_percentage_points"]])

    print("\n" + "=" * 72)
    print("%-8s %-26s %8s %8s %8s  %s" % ("반응", "유형", "반응물", "+조건", "+Pd", "적용"))
    for r in results:
        d = r["diagnostics"]
        print("%-8s %-26s %8.1f %8.1f %8s  %s" %
              (r["unique_step_id"], r["reaction_class"][:26], d["bare_input_percent"],
               d["condition_augmented_percent"],
               ("%.1f" % d["pd_filled_percent"]) if d["pd_filled_percent"] is not None else "-",
               "O" if r["applicable_as_yield_prediction"] else "X"))
    print("\n대조군 %d건  MAE %.2f %%p  R² %.4f  순위 뒤바뀜 %d쌍 / %d쌍"
          % (len(ev), mae, r2, len(flips), len(controls) * (len(controls) - 1) // 2))
    print("=" * 72)
    print("보고 가능한 수율: %d건 / %d건"
          % (sum(1 for r in results if r["applicable_as_yield_prediction"]), len(results)))
    print("저장:", os.path.join(OUT, "yieldbert_route_results.json"))


if __name__ == "__main__":
    main()
