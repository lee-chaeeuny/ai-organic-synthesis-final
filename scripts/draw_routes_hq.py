#!/usr/bin/env python
"""
역합성 경로 트리를 고해상도로 직접 그린다.

AiZynthFinder 기본 렌더러는 약 1100px 로 고정되어 인쇄 품질에 미치지 못한다.
이 스크립트는 트리 구조를 읽어 분자를 각각 고해상도로 렌더링한 뒤 직접 배치한다.

aizynth-env 에서 실행:
    conda activate aizynth-env
    cd ~/synthesis_project/aizynth_data
    python draw_routes_hq.py

출력: ~/synthesis_project/figures/02_route_XX_hq.png
"""
import os
import pandas as pd
from PIL import Image, ImageDraw
from rdkit import Chem
from rdkit.Chem.Draw import rdMolDraw2D
import io

HOME = os.path.expanduser("~")
OUT = os.path.join(HOME, "synthesis_project", "figures")
os.makedirs(OUT, exist_ok=True)

CELL_W, CELL_H = 760, 560      # 분자 한 칸 크기
H_GAP, V_GAP = 220, 60         # 가로/세로 간격
MARGIN = 70
BORDER = 7
GREEN = (0, 150, 60)           # 구매 가능 (in stock)
ORANGE = (235, 150, 0)         # 중간체 / 목표물
LINE = (40, 40, 40)


def render_mol(smiles, w=CELL_W - 2 * BORDER, h=CELL_H - 2 * BORDER):
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        return None
    Chem.rdDepictor.Compute2DCoords(m)
    d = rdMolDraw2D.MolDraw2DCairo(w, h)
    o = d.drawOptions()
    o.bondLineWidth = 4
    o.minFontSize = 30
    o.maxFontSize = 52
    o.clearBackground = True
    rdMolDraw2D.PrepareAndDrawMolecule(d, m)
    d.FinishDrawing()
    return Image.open(io.BytesIO(d.GetDrawingText())).convert("RGB")


def collect(node, depth=0, nodes=None, edges=None, parent=None):
    """mol 노드만 수집하고, 반응을 건너뛰어 부모-자식 관계를 만든다."""
    if nodes is None:
        nodes, edges = [], []
    if node.get("type") == "mol":
        idx = len(nodes)
        nodes.append({
            "smiles": node.get("smiles", ""),
            "in_stock": bool(node.get("in_stock")),
            "depth": depth,
            "children": [],
        })
        if parent is not None:
            nodes[parent]["children"].append(idx)
            edges.append((parent, idx))
        for rxn in node.get("children") or []:
            for child in rxn.get("children") or []:
                collect(child, depth + 1, nodes, edges, idx)
    return nodes, edges


def layout(nodes):
    """잎 노드를 세로로 쌓고, 부모는 자식들의 중앙에 둔다."""
    leaf_y = [0]

    def assign(i):
        n = nodes[i]
        if not n["children"]:
            n["row"] = leaf_y[0]
            leaf_y[0] += 1
        else:
            for c in n["children"]:
                assign(c)
            rows = [nodes[c]["row"] for c in n["children"]]
            n["row"] = sum(rows) / len(rows)

    assign(0)
    return leaf_y[0]


def draw_route(tree, path):
    nodes, edges = collect(tree)
    n_leaves = layout(nodes)
    max_depth = max(n["depth"] for n in nodes)

    width = MARGIN * 2 + (max_depth + 1) * CELL_W + max_depth * H_GAP
    height = MARGIN * 2 + int(n_leaves * CELL_H + (n_leaves - 1) * V_GAP)
    canvas = Image.new("RGB", (width, height), "white")
    dr = ImageDraw.Draw(canvas)

    # 좌표 계산: depth 0(목표물)이 가장 오른쪽
    for n in nodes:
        n["x"] = MARGIN + (max_depth - n["depth"]) * (CELL_W + H_GAP)
        n["y"] = int(MARGIN + n["row"] * (CELL_H + V_GAP))

    # 연결선 먼저 (분자 뒤에 깔리도록)
    for parent, child in edges:
        p, c = nodes[parent], nodes[child]
        x1 = c["x"] + CELL_W
        y1 = c["y"] + CELL_H // 2
        x2 = p["x"]
        y2 = p["y"] + CELL_H // 2
        xm = (x1 + x2) // 2
        dr.line([(x1, y1), (xm, y1)], fill=LINE, width=6)
        dr.line([(xm, y1), (xm, y2)], fill=LINE, width=6)
        dr.line([(xm, y2), (x2, y2)], fill=LINE, width=6)
        # 반응 지점 표시
        dr.ellipse([xm - 16, y2 - 16, xm + 16, y2 + 16], fill=LINE)

    # 분자
    for n in nodes:
        img = render_mol(n["smiles"])
        color = GREEN if n["in_stock"] else ORANGE
        box = [n["x"], n["y"], n["x"] + CELL_W, n["y"] + CELL_H]
        dr.rounded_rectangle(box, radius=28, outline=color, width=BORDER, fill="white")
        if img:
            canvas.paste(img, (n["x"] + BORDER, n["y"] + BORDER))
        dr.rounded_rectangle(box, radius=28, outline=color, width=BORDER)

    canvas.save(path, dpi=(300, 300))
    return canvas.size, len(nodes), max_depth


def main():
    df = pd.read_json("imatinib.json.gz", orient="table")
    trees = df["trees"].iloc[0]
    n = min(3, len(trees))
    print("=" * 70)
    for i in range(n):
        path = os.path.join(OUT, f"02_route_{i:02d}_hq.png")
        size, n_nodes, depth = draw_route(trees[i], path)
        print(f"[생성] 02_route_{i:02d}_hq.png  {size[0]}x{size[1]}  "
              f"(분자 {n_nodes}개, 깊이 {depth})")
    print("=" * 70)
    print("초록 테두리 = 구매 가능 물질 / 주황 테두리 = 중간체·목표물")
    print("오른쪽이 목표물, 왼쪽으로 갈수록 출발물질")
    print(f"위치: {OUT}")


if __name__ == "__main__":
    main()
