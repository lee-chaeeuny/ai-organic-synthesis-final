#!/usr/bin/env python
"""
AiZynthFinder 트리에서 '정방향' 반응 SMILES를 추출한다.

AiZynthFinder 출력의 reaction 노드 smiles 는 역합성 템플릿(원자 매핑 포함)이라
Parrot / rxn_yields / DRFP 의 입력으로 바로 쓸 수 없다.
이 스크립트는 트리 구조를 이용해 다음을 만든다.

    반응물1.반응물2 >> 생성물

사용법:
    conda activate aizynth-env
    cd ~/synthesis_project/aizynth_data
    python extract_reactions.py imatinib.json.gz --top 10

출력:
    reactions_forward.csv   중복 제거된 정방향 반응 목록 (다음 단계 입력)
    routes_detail.csv       경로별 단계 상세
"""
import argparse
import pandas as pd


def collect(node, parent_smiles=None, route_id=0, rows=None):
    """mol -> reaction -> mol 구조를 따라가며 정방향 반응을 만든다."""
    if rows is None:
        rows = []

    ntype = node.get("type")
    children = node.get("children") or []

    if ntype == "mol":
        for ch in children:
            collect(ch, node.get("smiles"), route_id, rows)

    elif ntype == "reaction":
        product = parent_smiles
        reactants = [c.get("smiles") for c in children if c.get("type") == "mol"]
        if product and reactants:
            meta = node.get("metadata") or {}
            rows.append({
                "route_id": route_id,
                "product": product,
                "reactants": ".".join(reactants),
                "reaction_smiles": ".".join(reactants) + ">>" + product,
                "n_reactants": len(reactants),
                "policy_probability": meta.get("policy_probability", ""),
                "template_hash": meta.get("template_hash", ""),
                "retro_template": node.get("smiles", ""),
            })
        for ch in children:
            collect(ch, parent_smiles, route_id, rows)

    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonfile")
    ap.add_argument("--top", type=int, default=10)
    args = ap.parse_args()

    df = pd.read_json(args.jsonfile, orient="table")
    row = df.iloc[0]
    trees = row["trees"]

    all_rows = []
    n = min(args.top, len(trees))
    for i, tree in enumerate(trees[:n]):
        all_rows.extend(collect(tree, route_id=i))

    detail = pd.DataFrame(all_rows)
    detail.to_csv("routes_detail.csv", index=False)

    # 중복 제거: 같은 반응이 여러 경로에 나타남
    uniq = (detail
            .drop_duplicates(subset=["reaction_smiles"])
            .reset_index(drop=True))
    uniq.insert(0, "rxn_id", [f"rxn{i:03d}" for i in range(len(uniq))])
    uniq[["rxn_id", "reaction_smiles", "reactants", "product",
          "n_reactants", "policy_probability", "route_id"]].to_csv(
        "reactions_forward.csv", index=False)

    print("=" * 78)
    print(f"경로 {n}개에서 반응 {len(detail)}건 추출, 중복 제거 후 {len(uniq)}건")
    print("=" * 78)
    for _, r in uniq.iterrows():
        print(f"\n[{r['rxn_id']}]  p={r['policy_probability']}  (route {r['route_id']})")
        print(f"  반응물 : {r['reactants']}")
        print(f"  생성물 : {r['product']}")
    print("\n" + "=" * 78)
    print("reactions_forward.csv  저장  <- Parrot / 수율모델 입력")
    print("routes_detail.csv      저장  <- 경로별 상세")


if __name__ == "__main__":
    main()
