#!/usr/bin/env python
"""DRFP + 랜덤 포레스트 회귀: AstraZeneca ELN 자료로 학습하고 경로 반응에 적용한다.

교안 W13 2.2 / 예시 SKILL: "DRFP 자체는 지문이며 수율은 회귀 모델이 낸다."
지금까지는 지문만 만들었으므로 회귀 모델을 학습하고 성능(MAE, R²)을 기록한다.

입력 지문은 저장소와 같은 설정을 쓴다: 2048비트, 반경 3, rings 포함.

실행 (rxn-env):
    conda activate rxn-env
    cd ~/synthesis_project/imatinib-synthesis/scripts
    python 06_drfp_rf.py              # 구조 확인 후 학습까지
    python 06_drfp_rf.py --inspect    # 데이터 구조만 보고 끝

출력: ../data/yields/drfp_route_results.json
      ../data/yields/drfp_heldout_metrics.json
"""
import os
import csv
import sys
import gzip
import json
import time
import pickle
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PROJ = os.path.abspath(os.path.join(ROOT, ".."))
OUT = os.path.join(ROOT, "data", "yields")
RXNS = os.path.join(ROOT, "data", "routes", "reactions_forward.csv")
COND = os.path.join(ROOT, "data", "conditions", "imatinib_conditions.csv")
NAMED = os.path.join(ROOT, "data", "conditions", "conditions_named.csv")
AZ_DIR = os.path.join(PROJ, "drfp", "data", "az")
AZ_PKL = os.path.join(AZ_DIR, "az-2048-3-true.pkl.gz")
AZ_CSV = os.path.join(AZ_DIR, "az_no_rdkit.csv")
os.makedirs(OUT, exist_ok=True)

BITS, RADIUS, TREES = 2048, 3, 1000
SLOTS = ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2")


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def describe(obj, name="object", depth=0):
    pad = "  " * depth
    t = type(obj).__name__
    if isinstance(obj, (list, tuple)):
        print("%s%s: %s, 길이 %d" % (pad, name, t, len(obj)))
        for i, v in enumerate(obj[:4]):
            describe(v, "[%d]" % i, depth + 1)
    elif isinstance(obj, dict):
        print("%s%s: dict, 키 %s" % (pad, name, list(obj.keys())[:10]))
        for k in list(obj.keys())[:4]:
            describe(obj[k], str(k), depth + 1)
    else:
        shape = getattr(obj, "shape", None)
        print("%s%s: %s%s" % (pad, name, t, ("  shape=%s" % (shape,)) if shape is not None else ""))


def load_az(split_index=0):
    """저장소의 AZ 지문 묶음을 읽는다.

    구조: [split0, split1, ...] 각 split = {"train"/"valid"/"test": {"X","y","mapping","smiles"}}
    예시 SKILL 과 같이 train+valid(577건)로 학습하고 test(225건)로 성능을 잰다.
    """
    if not os.path.exists(AZ_PKL):
        sys.exit("AZ 지문 파일 없음: %s\n drfp 저장소를 clone 했는지 확인할 것." % AZ_PKL)
    with gzip.open(AZ_PKL, "rb") as f:
        data = pickle.load(f)

    import numpy as np

    if isinstance(data, dict) and "train" in data:
        splits = [data]
    elif isinstance(data, (list, tuple)) and data and isinstance(data[0], dict) \
            and "train" in data[0]:
        splits = list(data)
    else:
        print("--- az-2048-3-true.pkl.gz 구조 ---")
        describe(data, "root")
        sys.exit("pkl 구조를 알아보지 못했다. 위 구조를 보고 알려줄 것.")

    if split_index >= len(splits):
        sys.exit("분할 %d 번이 없다. 전체 %d개." % (split_index, len(splits)))
    sp = splits[split_index]
    print("분할 묶음 %d개 중 %d번 사용" % (len(splits), split_index))

    Xtr = np.concatenate([np.asarray(sp["train"]["X"]), np.asarray(sp["valid"]["X"])])
    ytr = np.concatenate([np.asarray(sp["train"]["y"], dtype=float),
                          np.asarray(sp["valid"]["y"], dtype=float)])
    Xte = np.asarray(sp["test"]["X"])
    yte = np.asarray(sp["test"]["y"], dtype=float)
    print("  train %d + valid %d = %d건, test %d건"
          % (len(sp["train"]["y"]), len(sp["valid"]["y"]), len(ytr), len(yte)))
    return Xtr, ytr, Xte, yte


def top1_conditions():
    out = {}
    for r in read_rows(COND):
        if r.get("top-k") == "top-1":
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
    ap.add_argument("--inspect", action="store_true", help="데이터 구조만 확인하고 끝낸다")
    ap.add_argument("--trees", type=int, default=TREES)
    ap.add_argument("--split", type=int, default=0, help="분할 묶음 번호")
    args = ap.parse_args()

    t0 = time.time()
    print("=" * 72)
    if os.path.exists(AZ_CSV):
        rows = read_rows(AZ_CSV)
        print("az_no_rdkit.csv : %d행, 열 %s" % (len(rows), list(rows[0].keys()) if rows else []))
    print("=" * 72)

    Xtr, ytr, Xte, yte = load_az(args.split)
    print("학습·검증 %d건, 시험 %d건, 지문 %d비트" % (len(ytr), len(yte), Xtr.shape[1]))
    print("수율 범위: 학습 %.2f~%.2f, 시험 %.2f~%.2f"
          % (ytr.min(), ytr.max(), yte.min(), yte.max()))
    if args.inspect:
        return

    try:
        import numpy as np
        from sklearn.ensemble import RandomForestRegressor
    except Exception as e:
        sys.exit("scikit-learn 이 필요하다: %s\n  pip install scikit-learn" % e)

    print("\n랜덤 포레스트 학습 중 (나무 %d그루) ..." % args.trees)
    rf = RandomForestRegressor(n_estimators=args.trees, random_state=20261217, n_jobs=-1)
    rf.fit(Xtr, ytr)

    pred = rf.predict(Xte)
    mae = float(np.mean(np.abs(pred - yte)))
    ybar = float(yte.mean())
    r2 = 1.0 - float(np.sum((pred - yte) ** 2) / np.sum((yte - ybar) ** 2))
    base = float(np.mean(np.abs(yte - ybar)))
    print("시험 %d건  MAE %.2f %%p  R² %.4f  (평균 예측 기준 MAE %.2f %%p)"
          % (len(yte), mae, r2, base))

    metrics = {
        "dataset": "AstraZeneca ELN (drfp 저장소 data/az)",
        "repository": "https://github.com/reymond-group/drfp",
        "fingerprint": "DRFP %d bit, radius %d, rings 포함" % (Xtr.shape[1], RADIUS),
        "train_plus_validation_samples": int(len(ytr)),
        "test_samples": int(len(yte)),
        "fingerprint_dimensions": int(Xtr.shape[1]),
        "random_forest_trees": int(args.trees),
        "drfp_random_forest_mae_percentage_points": round(mae, 2),
        "drfp_random_forest_r2": round(r2, 4),
        "mean_baseline_mae_percentage_points": round(base, 2),
        "random_state": 20261217,
        "split_index": args.split,
    }
    json.dump(metrics, open(os.path.join(OUT, "drfp_heldout_metrics.json"), "w"),
              ensure_ascii=False, indent=2)

    # ---- 경로 반응 ----
    try:
        from drfp import DrfpEncoder
    except Exception as e:
        sys.exit("drfp 를 불러오지 못했다: %s" % e)

    rxn_rows = read_rows(RXNS)
    conds = top1_conditions()
    classes = reaction_classes()
    bare, aug = [], []
    for r in rxn_rows:
        s = r["reaction_smiles"]
        c = conds.get(s)
        if c is None:
            prod = s.split(">>")[1]
            cand = [v for k, v in conds.items()
                    if k.split(">>")[1] == prod
                    and set(k.split(">>")[0].split(".")) == set(r["reactants"].split("."))]
            c = cand[0] if cand else []
        bare.append(s)
        aug.append(augment(s, c))

    print("\n경로 반응 지문 생성 중 ...")
    fps = DrfpEncoder.encode(aug, n_folded_length=Xtr.shape[1], radius=RADIUS, rings=True)
    fps = np.asarray(fps)
    preds = rf.predict(fps)
    per_tree = np.stack([t.predict(fps) for t in rf.estimators_])
    stds = per_tree.std(axis=0)

    results = []
    for i, r in enumerate(rxn_rows):
        rid = r["rxn_id"]
        klass = classes.get(rid, "")
        in_domain = "buchwald" in klass.lower()
        has_cond = aug[i] != bare[i]
        missing = []
        if not in_domain:
            missing.append("학습 반응군(아릴 할라이드 + 아민 C-N 커플링) 밖")
        if not has_cond:
            missing.append("조건 성분 없음")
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
            "reaction_smiles_condition_augmented": aug[i],
            "raw_model_output_percent": round(float(preds[i]), 2),
            "tree_prediction_standard_deviation_percentage_points": round(float(stds[i]), 2),
        })

    payload = {
        "model": "DRFP + RandomForestRegressor",
        "repository": "https://github.com/reymond-group/drfp",
        "fingerprint": metrics["fingerprint"],
        "regressor": "sklearn RandomForestRegressor(n_estimators=%d)" % args.trees,
        "training_data": metrics["dataset"],
        "condition_source": "Parrot top-1 (ASKCOS 미수행)",
        "route_step_results": results,
        "route_ranking_permitted": False,
        "notes": ["DRFP 는 지문이며 수율은 회귀 모델이 낸다.",
                  "단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 만들지 않는다."],
        "elapsed_sec": round(time.time() - t0, 1),
    }
    json.dump(payload, open(os.path.join(OUT, "drfp_route_results.json"), "w"),
              ensure_ascii=False, indent=2)

    print("\n" + "=" * 72)
    print("%-8s %-26s %9s %9s  %s" % ("반응", "유형", "예측(%)", "나무편차", "적용"))
    for r in results:
        print("%-8s %-26s %9.1f %9.1f  %s" %
              (r["unique_step_id"], r["reaction_class"][:26], r["raw_model_output_percent"],
               r["tree_prediction_standard_deviation_percentage_points"],
               "O" if r["applicable_as_yield_prediction"] else "X"))
    print("=" * 72)
    print("보고 가능한 수율: %d건 / %d건"
          % (sum(1 for r in results if r["applicable_as_yield_prediction"]), len(results)))
    print("저장:", OUT)


if __name__ == "__main__":
    main()
