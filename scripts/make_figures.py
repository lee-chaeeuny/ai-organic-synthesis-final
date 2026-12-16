#!/usr/bin/env python
"""
보고서용 구조 이미지 생성 (v2 — 고해상도)

aizynth-env 에서 실행:
    conda activate aizynth-env
    cd ~/synthesis_project/aizynth_data
    python make_figures.py

생성물: ~/synthesis_project/figures/
"""
import os
import glob
import pandas as pd
from rdkit import Chem
from rdkit.Chem import Draw, AllChem
from rdkit.Chem.Draw import rdMolDraw2D

HOME = os.path.expanduser("~")
PROJ = os.path.join(HOME, "synthesis_project")
OUT = os.path.join(PROJ, "figures")
os.makedirs(OUT, exist_ok=True)

TARGET = "CC1=C(C=C(C=C1)NC(=O)C1=CC=C(CN2CCN(C)CC2)C=C1)NC1=NC=CC(=N1)C1=CC=CN=C1"

# 인쇄 품질 기준: A4 본문 폭(약 16cm)에 300dpi 로 넣으려면 가로 1900px 이상 필요
BIG = (2200, 1550)      # 단일 분자
RXN = (3200, 900)       # 반응식
GRID = (700, 560)       # 격자 한 칸


def save_mol(smiles, path, size=BIG, legend=""):
    m = Chem.MolFromSmiles(smiles)
    if m is None:
        print(f"  [건너뜀] 파싱 실패: {smiles[:40]}")
        return False
    Chem.rdDepictor.Compute2DCoords(m)
    d = rdMolDraw2D.MolDraw2DCairo(*size)
    o = d.drawOptions()
    o.addStereoAnnotation = True
    o.bondLineWidth = 3          # 선을 굵게 해야 축소해도 살아남는다
    o.minFontSize = 28
    o.maxFontSize = 46
    o.legendFontSize = 40
    rdMolDraw2D.PrepareAndDrawMolecule(d, m, legend=legend)
    d.FinishDrawing()
    open(path, "wb").write(d.GetDrawingText())
    return True


def save_reaction(rxn_smiles, path, size=RXN):
    try:
        rxn = AllChem.ReactionFromSmarts(rxn_smiles, useSmiles=True)
        d = rdMolDraw2D.MolDraw2DCairo(*size)
        o = d.drawOptions()
        o.bondLineWidth = 3
        o.minFontSize = 26
        o.maxFontSize = 42
        d.DrawReaction(rxn)
        d.FinishDrawing()
        open(path, "wb").write(d.GetDrawingText())
        return True
    except Exception as e:
        print(f"  [건너뜀] 반응 그리기 실패: {type(e).__name__}")
        return False


def save_routes():
    """AiZynthFinder 경로 트리를 가능한 한 큰 해상도로 저장한다."""
    from aizynthfinder.reactiontree import ReactionTree
    df = pd.read_json("imatinib.json.gz", orient="table")
    trees = df["trees"].iloc[0]
    n = min(3, len(trees))

    for i in range(n):
        rt = ReactionTree.from_dict(trees[i])
        path = os.path.join(OUT, f"02_route_{i:02d}.png")
        img = None

        # 1순위: 분자 그림 크기를 키울 수 있는 경로
        try:
            from aizynthfinder.utils.image import RouteImageFactory
            img = RouteImageFactory(trees[i], content="both",
                                    margin=120, mol_size=(600, 450)).image
        except TypeError:
            try:
                from aizynthfinder.utils.image import RouteImageFactory
                img = RouteImageFactory(trees[i], margin=120).image
            except Exception:
                img = None
        except Exception:
            img = None

        # 2순위: 기본 렌더러
        if img is None:
            img = rt.to_image()

        w, h = img.size
        # 3순위: 그래도 작으면 고품질 보간으로 확대 (선명도는 늘지 않으나 계단현상은 줄어듦)
        if w < 1900:
            from PIL import Image
            scale = 1900 / w
            img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
            print(f"  [확대] route_{i:02d}: {w}px -> {img.size[0]}px")

        img.save(path, dpi=(300, 300))
        print(f"[생성] 02_route_{i:02d}.png  {img.size[0]}x{img.size[1]}  "
              f"(단계 {len(list(rt.reactions()))})")


def main():
    print("=" * 70)

    p = os.path.join(OUT, "01_target_imatinib.png")
    if save_mol(TARGET, p, legend="Imatinib (C29H31N7O, MW 493.6)"):
        print(f"[생성] 01_target_imatinib.png  {BIG[0]}x{BIG[1]}")

    try:
        save_routes()
    except Exception as e:
        print(f"[실패] 경로 트리: {type(e).__name__}: {e}")
        print("       aizynth-env 에서 실행했는지 확인하세요.")

    csv = "reactions_forward.csv"
    if os.path.exists(csv):
        rdf = pd.read_csv(csv)
        for _, r in rdf.iterrows():
            path = os.path.join(OUT, f"03_reaction_{r['rxn_id']}.png")
            if save_reaction(r["reaction_smiles"], path):
                print(f"[생성] 03_reaction_{r['rxn_id']}.png  {RXN[0]}x{RXN[1]}")

        blocks, seen = [], set()
        for s in rdf["reactants"]:
            for part in str(s).split("."):
                part = part.strip()
                if part and part not in seen:
                    seen.add(part)
                    m = Chem.MolFromSmiles(part)
                    if m:
                        Chem.rdDepictor.Compute2DCoords(m)
                        blocks.append(m)
        if blocks:
            img = Draw.MolsToGridImage(
                blocks, molsPerRow=3, subImgSize=GRID,
                legends=[f"BB{i+1}" for i in range(len(blocks))],
                useSVG=False)
            path = os.path.join(OUT, "04_building_blocks.png")
            img.save(path, dpi=(300, 300))
            print(f"[생성] 04_building_blocks.png  (출발물질 {len(blocks)}종)")
    else:
        print(f"[건너뜀] {csv} 없음")

    print("=" * 70)
    files = sorted(glob.glob(os.path.join(OUT, "*.png")))
    print(f"총 {len(files)}개 이미지")
    for f in files[:4]:
        from PIL import Image
        print(f"  {os.path.basename(f):32s} {Image.open(f).size}")
    print(f"위치: {OUT}")


if __name__ == "__main__":
    main()
