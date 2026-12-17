#!/usr/bin/env python
"""SynthEx 실행 결과를 results/imatinib/raw/ 로 옮기고 보고서용으로 요약한다.

SynthEx 는 AiZynthFinder 와 접근이 달라(LLM 기반 전략 생성) 결과를 나란히 두면
템플릿 기반 탐색과의 차이를 보일 수 있다. 지금까지 manifest 와 strategies 만
저장소에 들어가 있어 보고서가 SynthEx 를 두 문장으로만 다루었다.

실행 (rxn-env):
    cd ~/synthesis_project/imatinib-synthesis
    python skill/synthesis-report/scripts/09_synthex.py

출력: results/imatinib/raw/synthex_routes.json
      results/imatinib/raw/synthex_reviewed_routes.json
      results/imatinib/raw/synthex_summary.json
      results/imatinib/tables/synthex_routes.csv
"""
import os
import csv
import sys
import json
import shutil
import argparse
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJ = ROOT.parent
SRC = PROJ / "synthex" / "runs" / "imatinib"
RES = ROOT / "results" / "imatinib"
RAW = RES / "raw"
TAB = RES / "tables"


def jload(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def walk_strings(obj, keys, out, depth=0):
    """중첩 구조에서 관심 키의 값을 모은다."""
    if depth > 8:
        return
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in keys and isinstance(v, (str, int, float, bool)):
                out.setdefault(k, []).append(v)
            walk_strings(v, keys, out, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            walk_strings(v, keys, out, depth + 1)


def collect_reactions(obj, out, depth=0):
    """'>>' 가 들어간 문자열을 반응 SMILES 로 본다."""
    if depth > 10:
        return
    if isinstance(obj, str):
        if ">>" in obj and len(obj) > 10:
            out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_reactions(v, out, depth + 1)
    elif isinstance(obj, list):
        for v in obj:
            collect_reactions(v, out, depth + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--show-structure", action="store_true",
                    help="첫 경로의 키 구조만 보여주고 끝낸다")
    args = ap.parse_args()

    if not SRC.is_dir():
        sys.exit("SynthEx 실행 폴더가 없다: %s" % SRC)
    RAW.mkdir(parents=True, exist_ok=True)
    TAB.mkdir(parents=True, exist_ok=True)

    routes = jload(SRC / "routes.json")
    reviewed = jload(SRC / "reviewed_routes.json")
    strategies = jload(SRC / "strategies.json")
    manifest = jload(SRC / "manifest.json")

    if args.show_structure:
        def keys_of(o, d=0, pre=""):
            if d > 3:
                return
            if isinstance(o, dict):
                for k, v in o.items():
                    print("   " * d + "%s%s: %s" % (pre, k, type(v).__name__))
                    keys_of(v, d + 1)
            elif isinstance(o, list) and o:
                print("   " * d + "[0 of %d]" % len(o))
                keys_of(o[0], d + 1)
        print("--- routes[0] ---")
        keys_of(routes[0])
        print("--- reviewed_routes[0] ---")
        keys_of(reviewed[0])
        return

    for name, obj in (("synthex_routes.json", routes),
                      ("synthex_reviewed_routes.json", reviewed),
                      ("synthex_strategies.json", strategies),
                      ("synthex_manifest.json", manifest)):
        (RAW / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2),
                                encoding="utf-8")
    print("원본 4개를 raw/ 로 복사")

    strat_list = strategies.get("strategies") if isinstance(strategies, dict) else strategies
    if isinstance(strat_list, list):
        strat_text = [s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
                      for s in strat_list]
    else:
        strat_text = [str(strat_list)]

    rows, summary_routes = [], []
    for i, (r, rv) in enumerate(zip(routes, reviewed), 1):
        rxns = []
        collect_reactions(r, rxns)
        verdict = {}
        walk_strings(rv, {"is_satisfactory", "feasibility_category", "balance_check",
                          "verdict", "status"}, verdict)
        notes = {}
        walk_strings(rv, {"comment", "issue", "problem", "reason", "critique",
                          "description", "summary"}, notes)
        note_text = " / ".join(
            str(x) for vals in notes.values() for x in vals if isinstance(x, str))[:600]

        n_steps = 0
        def count_steps(o, d=0):
            global_n = 0
            if d > 6:
                return 0
            if isinstance(o, dict):
                if "steps" in o and isinstance(o["steps"], list):
                    return len(o["steps"])
                for v in o.values():
                    global_n = max(global_n, count_steps(v, d + 1))
            elif isinstance(o, list):
                for v in o:
                    global_n = max(global_n, count_steps(v, d + 1))
            return global_n
        n_steps = count_steps(r)

        summary_routes.append({
            "route_index": i,
            "n_steps": n_steps,
            "n_reaction_strings": len(rxns),
            "reaction_smiles": rxns[:6],
            "verdict": {k: v[0] for k, v in verdict.items()},
            "critic_notes": note_text,
        })
        rows.append([i, n_steps,
                     " | ".join(rxns[:3]),
                     "; ".join("%s=%s" % (k, v[0]) for k, v in verdict.items()),
                     note_text[:300]])

    summary = {
        "model": "SynthEx",
        "repository": "https://github.com/schwallergroup/synthex/tree/submission",
        "run_id": manifest.get("run_id"),
        "target": manifest.get("target"),
        "provider": manifest.get("provider"),
        "status": manifest.get("status"),
        "current_stage": manifest.get("current_stage"),
        "n_strategies": len(strat_text),
        "strategies": strat_text,
        "n_routes": len(routes),
        "routes": summary_routes,
        "representation": "SynthEx 는 경로를 원자 단위 편집 연산(ReactionJSON)으로 저장한다. "
                          "AiZynthFinder 와 달리 반응 SMILES 형태의 기록이 없으므로 두 모델의 "
                          "경로를 같은 표에 나란히 두지 않는다.",
        "note": "analyses 단계는 LLM 호출 한도로 미완료.",
    }
    (RAW / "synthex_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    with open(TAB / "synthex_routes.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["route_index", "n_steps", "reaction_smiles", "verdict", "critic_notes"])
        w.writerows(rows)

    print("=" * 72)
    print("전략 %d개" % len(strat_text))
    for s in strat_text:
        print("   -", s[:150])
    print("\n경로 %d개" % len(routes))
    for r in summary_routes:
        print("   경로 %d: 단계 %d개  판정 %s" %
              (r["route_index"], r["n_steps"], r["verdict"] or "없음"))
        for x in r["reaction_smiles"][:3]:
            print("      ", x[:110])
        if r["critic_notes"]:
            print("       검토:", r["critic_notes"][:150])
    print("=" * 72)
    print("저장: raw/synthex_summary.json, tables/synthex_routes.csv")


if __name__ == "__main__":
    main()
