#!/usr/bin/env python
"""results/<이름>/raw/ 의 모델 원본 출력을 읽어 summary.json 과 tables/*.csv 를 만든다.

보고서를 쓰는 모델은 원본이 아니라 이 스크립트의 출력에서 수치를 가져온다.
표준 라이브러리만 쓴다.

사용: python collect_results.py --dir results/imatinib
"""
import os
import csv
import sys
import json
import argparse
from pathlib import Path

SLOTS = [("catalyst1", "촉매/리간드"), ("solvent1", "용매1"), ("solvent2", "용매2"),
         ("reagent1", "시약1"), ("reagent2", "시약2")]

# 같은 후보 안에 함께 있으면 서로 반응해 소모되는 조합 (교안 W13 1.6)
CONFLICTS = [
    (["수소화나트륨", "수소화리튬알루미늄"], ["물", "메탄올", "에탄올", "아이소프로판올", "1-뷰탄올"],
     "수소화물이 양성자성 물질과 반응해 수소 기체를 내며 소모된다"),
    (["3-클로로과벤조산"], ["수산화나트륨", "탄산나트륨", "탄산칼륨", "탄산세슘", "수소화나트륨"],
     "과산이 염기와 반응해 산화제로 쓰이지 못한다"),
    (["p-TsOH", "트라이플루오로아세트산", "염화수소"],
     ["수산화나트륨", "탄산나트륨", "탄산칼륨", "탄산세슘", "수소화나트륨", "트라이에틸아민", "DIPEA"],
     "산과 염기가 서로 중화된다"),
    (["염화티오닐", "옥살릴 클로라이드"], ["물", "메탄올", "에탄올"],
     "산 염화물 생성 시약이 양성자성 물질과 반응해 분해된다"),
]


def read_json(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def read_rows(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(p, header, rows):
    with open(p, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


class Names:
    def __init__(self, path):
        d = read_json(path)
        self.c = d.get("compounds", {})
        self.classes = d.get("reaction_classes", {})
        self.missing = set()

    def ko(self, smiles):
        e = self.c.get(smiles)
        if not e or not e.get("ko"):
            self.missing.add(smiles)
            return None
        return e["ko"]

    def comp(self, smiles):
        e = self.c.get(smiles) or {}
        pc = e.get("pubchem") or {}
        return {"smiles": smiles, "name_ko": self.ko(smiles), "pubchem_cid": pc.get("cid")}


def label(c):
    return c["name_ko"] or c["smiles"]


def find_conflicts(names_in_candidate):
    out = []
    joined = [n for n in names_in_candidate if n]
    for group_a, group_b, why in CONFLICTS:
        a = [n for n in joined if any(k in n for k in group_a)]
        b = [n for n in joined if any(k in n for k in group_b)]
        if a and b:
            out.append("%s + %s: %s" % (a[0], b[0], why))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, type=Path)
    args = ap.parse_args()
    root, raw = args.dir, args.dir / "raw"
    if not raw.is_dir():
        sys.exit("raw/ 폴더가 없다: %s" % raw)

    names = Names(root / "names.json")
    inp = read_json(root / "input.json")
    steps = sorted(read_json(raw / "route_reactions.json"), key=lambda s: s["forward_step"])

    # ---------------- 경로 ----------------
    rsum = read_rows(raw / "aizynth_routes_summary.csv")
    mv = read_json(raw / "model_versions.json") if (raw / "model_versions.json").exists() else {}
    named = read_rows(raw / "parrot_top3_named.csv")
    cls_by_rxn = {r["반응번호"]: r["반응유형"] for r in named}

    out_steps = []
    intermediates = {s["product"] for s in steps}
    for s in steps:
        out_steps.append({
            "forward_step": s["forward_step"],
            "id": s["unique_reaction_id"],
            "reaction_smiles": s["forward_reaction_smiles"],
            "reaction_class_ko": cls_by_rxn.get(s["unique_reaction_id"], "미확인"),
            "reactants": [dict(names.comp(x),
                               stock=("앞 단계 생성물" if x in intermediates else "ZINC"))
                          for x in s["reactants"]],
            "product": names.comp(s["product"]),
            "product_formula": s.get("product_formula"),
            "atoms_lost_from_reactants": s.get("atoms_lost_from_reactants"),
            "atom_balance_ok": s.get("atom_balance_ok"),
            "policy_probability": round(float(s["policy_probability"]), 4),
        })

    route = {
        "target_smiles": inp["smiles"],
        "adopted_route_steps": len(out_steps),
        "search": {
            "routes_in_summary": len(rsum),
            "top_score": max(float(r["score"]) for r in rsum) if rsum else None,
            "model": (mv.get("models", {}).get("AiZynthFinder") or {}),
        },
        "steps": out_steps,
    }

    # ---------------- 조건 ----------------
    conditions = {}
    for s in out_steps:
        rows = [r for r in named if r["반응번호"] == s["id"]]
        rows.sort(key=lambda r: int(r["순위"]))
        cands = []
        for r in rows[:3]:
            comps = {ko: r[ko].strip() for _c, ko in SLOTS if r.get(ko, "").strip()}
            reactant_names = [x["name_ko"] for x in s["reactants"]]
            flags = find_conflicts(list(comps.values()) + reactant_names)
            cands.append({"rank": int(r["순위"]), "components": comps,
                          "score": float(r["점수"]), "review_flags": flags})
        conditions[s["id"]] = {
            "parrot": cands,
            "askcos": None,
            "askcos_note": "환경 제약으로 실행하지 않았다. 반응 온도를 내는 모델이 없다.",
            "temperature_predicted": False,
        }

    # ---------------- 수율 ----------------
    yb = read_json(raw / "yieldbert_route_results.json")
    dr = read_json(raw / "drfp_route_results.json")
    met = read_json(raw / "drfp_heldout_metrics.json")
    yb_by = {r["unique_step_id"]: r for r in yb["route_step_results"]}
    dr_by = {r["unique_step_id"]: r for r in dr["route_step_results"]}

    per_step = {}
    for s in out_steps:
        a, b = yb_by.get(s["id"]), dr_by.get(s["id"])
        app = {"yieldbert": bool(a and a["applicable_as_yield_prediction"]),
               "drfp": bool(b and b["applicable_as_yield_prediction"])}
        reported = None
        if app["yieldbert"]:
            reported = round(a["raw_model_output_percent"], 2)
        elif app["drfp"]:
            reported = round(b["raw_model_output_percent"], 2)
        per_step[s["id"]] = {
            "yieldbert_raw_percent": round(a["raw_model_output_percent"], 2) if a else None,
            "drfp_raw_percent": round(b["raw_model_output_percent"], 2) if b else None,
            "drfp_tree_std_pp": round(b["tree_prediction_standard_deviation_percentage_points"], 2) if b else None,
            "applicable": app,
            "reasons": {"yieldbert": a["applicability_reason"] if a else None,
                        "drfp": b["applicability_reason"] if b else None},
            "reported_yield_percent": reported,
        }

    ctrl = yb.get("held_out_in_domain_controls", [])
    ev = yb.get("held_out_evaluation", {})
    yields = {
        "per_step": per_step,
        "checks": {
            "yieldbert": {
                "model": yb.get("model"),
                "checkpoint": yb.get("checkpoint"),
                "training_reaction_class": yb.get("training_reaction_class"),
                "held_out_n": ev.get("n_reactions"),
                "held_out_mae_pp": ev.get("mae_percentage_points"),
                "held_out_r2": ev.get("r2"),
                "mean_baseline_mae_pp": ev.get("mean_baseline_mae_percentage_points"),
                "in_domain_controls": ctrl,
                "rank_flips": yb.get("control_rank_flips", []),
            },
            "drfp_random_forest": {
                "dataset": met.get("dataset"),
                "train_plus_validation_samples": met.get("train_plus_validation_samples"),
                "test_samples": met.get("test_samples"),
                "fingerprint_bits": met.get("fingerprint_dimensions"),
                "random_forest_trees": met.get("random_forest_trees"),
                "mae_pp": met.get("drfp_random_forest_mae_percentage_points"),
                "r2": met.get("drfp_random_forest_r2"),
                "mean_baseline_mae_pp": met.get("mean_baseline_mae_percentage_points"),
            },
        },
        "ranking_permitted": False,
    }

    # ---------------- SynthEx ----------------
    synthex = {"executed": (raw / "synthex_manifest.json").exists()}
    if synthex["executed"]:
        try:
            m = read_json(raw / "synthex_manifest.json")
            synthex.update({k: m.get(k) for k in
                            ("model", "status", "current_stage", "failure") if k in m})
        except Exception as e:
            synthex["read_error"] = str(e)

    summary = {
        "target": {"name": inp["name"], "name_ko": inp.get("name_ko"), "smiles": inp["smiles"]},
        "route": route,
        "conditions": conditions,
        "yields": yields,
        "synthex": synthex,
        "models": mv.get("models", {}),
        "environment": mv.get("environment", {}),
        "names_missing": sorted(names.missing),
    }
    tables = root / "tables"
    tables.mkdir(exist_ok=True)

    write_csv(tables / "route_steps.csv",
              ["forward_step", "id", "reaction_class_ko", "reactants", "product",
               "product_formula", "atoms_lost", "policy_probability", "reactant_stock"],
              [[s["forward_step"], s["id"], s["reaction_class_ko"],
                " + ".join(label(r) for r in s["reactants"]), label(s["product"]),
                s["product_formula"], s["atoms_lost_from_reactants"], s["policy_probability"],
                "; ".join("%s: %s" % (label(r), r["stock"]) for r in s["reactants"])]
               for s in out_steps])

    rows = []
    for s in out_steps:
        for c in conditions[s["id"]]["parrot"]:
            rows.append([s["forward_step"], s["id"], "Parrot", c["rank"],
                         ", ".join("%s: %s" % (k, v) for k, v in c["components"].items()),
                         "%g" % c["score"], " / ".join(c["review_flags"])])
    write_csv(tables / "conditions_top3.csv",
              ["forward_step", "id", "model", "rank", "components", "score", "review_flags"], rows)

    write_csv(tables / "yields.csv",
              ["forward_step", "id", "yieldbert_raw_percent", "drfp_raw_percent",
               "drfp_tree_std_pp", "yieldbert_applicable", "drfp_applicable",
               "reported_yield_percent", "yieldbert_reason", "drfp_reason"],
              [[s["forward_step"], s["id"],
                per_step[s["id"]]["yieldbert_raw_percent"],
                per_step[s["id"]]["drfp_raw_percent"],
                per_step[s["id"]]["drfp_tree_std_pp"],
                per_step[s["id"]]["applicable"]["yieldbert"],
                per_step[s["id"]]["applicable"]["drfp"],
                per_step[s["id"]]["reported_yield_percent"],
                per_step[s["id"]]["reasons"]["yieldbert"],
                per_step[s["id"]]["reasons"]["drfp"]] for s in out_steps])

    # ---- 전체 반응·경로 (채택 경로 밖까지) ----
    all_fwd = read_rows(raw / "aizynth_reactions_forward.csv")
    routes_using = {}
    for r in all_fwd:
        routes_using.setdefault(r["rxn_id"], set()).add(r["route_id"])
    yb_all = {r["unique_step_id"]: r for r in yb["route_step_results"]}
    dr_all = {r["unique_step_id"]: r for r in dr["route_step_results"]}

    all_rows, all_cond_rows = [], []
    for r in all_fwd:
        rid = r["rxn_id"]
        a, b = yb_all.get(rid), dr_all.get(rid)
        all_rows.append([
            rid, cls_by_rxn.get(rid, "미확인"),
            " + ".join(label(names.comp(x)) for x in r["reactants"].split(".")),
            label(names.comp(r["product"])),
            round(float(r["policy_probability"]), 4),
            ",".join(sorted(routes_using.get(rid, []))),
            (a or {}).get("raw_model_output_percent"),
            (b or {}).get("raw_model_output_percent"),
            (b or {}).get("tree_prediction_standard_deviation_percentage_points"),
            bool(a and a["applicable_as_yield_prediction"]),
            bool(b and b["applicable_as_yield_prediction"]),
        ])
        rows3 = sorted([n for n in named if n["반응번호"] == rid], key=lambda n: int(n["순위"]))[:3]
        rnames = [label(names.comp(x)) for x in r["reactants"].split(".")]
        for n in rows3:
            comps = {ko: n[ko].strip() for _c, ko in SLOTS if n.get(ko, "").strip()}
            all_cond_rows.append([
                rid, cls_by_rxn.get(rid, "미확인"), int(n["순위"]),
                ", ".join("%s: %s" % (k, v) for k, v in comps.items()),
                float(n["점수"]), " / ".join(find_conflicts(list(comps.values()) + rnames))])

    write_csv(tables / "all_reactions.csv",
              ["id", "reaction_class_ko", "reactants", "product", "policy_probability",
               "routes", "yieldbert_raw_percent", "drfp_raw_percent", "drfp_tree_std_pp",
               "yieldbert_applicable", "drfp_applicable"], all_rows)
    write_csv(tables / "all_conditions_top3.csv",
              ["id", "reaction_class_ko", "rank", "components", "score", "review_flags"],
              all_cond_rows)
    write_csv(tables / "route_alternatives.csv",
              ["route_id", "n_steps", "n_precursors", "n_in_stock", "score", "precursors"],
              [[r["route_id"], r["n_steps"], r["n_precursors"], r["n_in_stock"],
                round(float(r["score"]), 4),
                " + ".join(label(names.comp(x.strip())) for x in r["precursors"].split(" . "))]
               for r in rsum])

    summary["all_reactions_count"] = len(all_fwd)
    summary["route_alternatives_count"] = len(rsum)
    summary["condition_conflicts"] = [
        {"id": x[0], "rank": x[2], "flag": x[5]} for x in all_cond_rows if x[5]]

    c = yields["checks"]
    m = [["Yield-BERT", "학습 외 반응 수", c["yieldbert"]["held_out_n"]],
         ["Yield-BERT", "MAE(%p)", c["yieldbert"]["held_out_mae_pp"]],
         ["Yield-BERT", "R²", c["yieldbert"]["held_out_r2"]],
         ["Yield-BERT", "평균 예측 기준 MAE(%p)", c["yieldbert"]["mean_baseline_mae_pp"]],
         ["Yield-BERT", "순위가 뒤바뀐 쌍", len(c["yieldbert"]["rank_flips"]) or "없음"]]
    for ct in c["yieldbert"]["in_domain_controls"]:
        m.append(["Yield-BERT", "대조 %s: 실측 / 예측 / 절대 오차(%%p)" % ct["row_index"],
                  "%.2f / %.2f / %.2f" % (ct["true_yield_percent"],
                                          ct["predicted_yield_percent"],
                                          ct["absolute_error_percentage_points"])])
    d = c["drfp_random_forest"]
    m += [["DRFP + 랜덤 포레스트", "학습·검증 반응 수", d["train_plus_validation_samples"]],
          ["DRFP + 랜덤 포레스트", "시험 반응 수", d["test_samples"]],
          ["DRFP + 랜덤 포레스트", "MAE(%p)", d["mae_pp"]],
          ["DRFP + 랜덤 포레스트", "R²", d["r2"]],
          ["DRFP + 랜덤 포레스트", "평균 예측 기준 MAE(%p)", d["mean_baseline_mae_pp"]]]
    write_csv(tables / "model_checks.csv", ["model", "check", "value"], m)

    (root / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    n_flag = sum(1 for s in out_steps for c2 in conditions[s["id"]]["parrot"] if c2["review_flags"])
    print("summary.json, tables/ 생성:", root)
    print("  채택 경로 %d단계 / 전체 반응 %d건 / 대안 경로 %d개"
          % (len(out_steps), len(all_fwd), len(rsum)))
    print("  조건 후보 %d개, 상충 표시 %d개, 보고 수율 %d건"
          % (len(all_cond_rows), len(summary["condition_conflicts"]),
             sum(1 for v in per_step.values() if v["reported_yield_percent"] is not None)))
    for q in summary["condition_conflicts"]:
        print("    상충: %s %d순위 — %s" % (q["id"], q["rank"], q["flag"]))
    if names.missing:
        print("  names.json 에 없는 화합물:", ", ".join(sorted(names.missing)))


if __name__ == "__main__":
    main()
