#!/usr/bin/env python
"""
AiZynthFinder 출력(.json.gz)에서 합성 경로를 추출한다.

사용법:
    conda activate aizynth-env
    cd ~/synthesis_project/aizynth_data
    python parse_routes.py imatinib.json.gz --top 10

출력:
    routes_summary.csv   경로별 요약 (단계수, 점수, 출발물질)
    reactions.csv        반응 단위 목록 (Parrot / 수율모델 입력으로 사용)
"""
import sys, json, gzip, argparse
import pandas as pd


def walk(node, depth=0, reactions=None, leaves=None):
    """역합성 트리를 순회해 반응 노드와 말단 분자(출발물질)를 수집한다."""
    if reactions is None:
        reactions = []
    if leaves is None:
        leaves = []

    ntype = node.get("type")
    children = node.get("children") or []

    if ntype == "reaction":
        meta = node.get("metadata") or {}
        reactions.append({
            "depth": depth,
            "reaction_smiles": node.get("smiles", ""),
            "mapped_reaction_smiles": meta.get("mapped_reaction_smiles", ""),
            "template_hash": meta.get("template_hash", ""),
            "classification": meta.get("classification", ""),
            "policy_probability": meta.get("policy_probability", ""),
            "policy_name": meta.get("policy_name", ""),
        })
    elif ntype == "mol":
        if not children:
            leaves.append({
                "smiles": node.get("smiles", ""),
                "in_stock": node.get("in_stock", None),
                "depth": depth,
            })

    for ch in children:
        walk(ch, depth + 1, reactions, leaves)

    return reactions, leaves


def build_reaction_smiles(node):
    """
    반응 노드의 smiles가 비어 있을 때,
    부모 분자(product)와 자식 분자(reactants)로 반응 SMILES를 조립한다.
    """
    pass  # 필요 시 확장


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonfile")
    ap.add_argument("--top", type=int, default=10, help="상위 몇 개 경로를 볼지")
    args = ap.parse_args()

    df = pd.read_json(args.jsonfile, orient="table")
    row = df.iloc[0]

    target = row["target"]
    trees = row["trees"]

    print("=" * 78)
    print(f"TARGET          : {target}")
    print(f"is_solved       : {row.get('is_solved')}")
    print(f"solved routes   : {row.get('number_of_solved_routes')}")
    print(f"routes returned : {len(trees)}")
    print(f"search time     : {row.get('search_time'):.2f} s")
    print("=" * 78)

    summary_rows = []
    reaction_rows = []

    n = min(args.top, len(trees))
    for i, tree in enumerate(trees[:n]):
        reactions, leaves = walk(tree)
        score = ""
        sc = tree.get("scores") or {}
        if isinstance(sc, dict) and sc:
            score = list(sc.values())[0]

        in_stock = sum(1 for l in leaves if l["in_stock"])
        summary_rows.append({
            "route_id": i,
            "n_steps": len(reactions),
            "n_precursors": len(leaves),
            "n_in_stock": in_stock,
            "score": score,
            "precursors": " . ".join(l["smiles"] for l in leaves),
        })

        for j, r in enumerate(reactions):
            reaction_rows.append({
                "route_id": i,
                "step": j,
                "depth": r["depth"],
                **{k: v for k, v in r.items() if k != "depth"},
            })

        print(f"\n[route {i}]  steps={len(reactions)}  precursors={len(leaves)} "
              f"(in stock: {in_stock})  score={score}")
        for j, r in enumerate(reactions):
            cls = r["classification"] or "(분류 없음)"
            prob = r["policy_probability"]
            print(f"   step {j} (depth {r['depth']}): {cls}   p={prob}")
            rs = r["reaction_smiles"] or r["mapped_reaction_smiles"]
            if rs:
                print(f"      {rs[:150]}")
        print("   출발물질:")
        for l in leaves:
            mark = "재고O" if l["in_stock"] else "재고X"
            print(f"      [{mark}] {l['smiles']}")

    sdf = pd.DataFrame(summary_rows)
    rdf = pd.DataFrame(reaction_rows)
    sdf.to_csv("routes_summary.csv", index=False)
    rdf.to_csv("reactions.csv", index=False)

    print("\n" + "=" * 78)
    print(f"routes_summary.csv  저장 ({len(sdf)} 경로)")
    print(f"reactions.csv       저장 ({len(rdf)} 반응)")
    if rdf.empty:
        print("\n[주의] 반응이 하나도 추출되지 않았습니다.")
        print("트리 구조가 예상과 다를 수 있습니다. 아래 구조를 확인하세요:")
        print(json.dumps(trees[0], indent=2)[:1500])


if __name__ == "__main__":
    main()
