#!/usr/bin/env python
"""
Parrot 출력(SMILES)을 사람이 읽을 수 있는 화학명 표로 변환한다.

사용법:
    python name_conditions.py imatinib_conditions.csv --top 3
출력:
    conditions_named.csv  / 화면 표
"""
import argparse
import pandas as pd

NAMES = {
    # 용매
    "CN(C)C=O": "DMF", "C1COCCO1": "1,4-다이옥산", "C1CCOC1": "THF",
    "CC(C)O": "아이소프로판올", "Cc1ccccc1": "톨루엔", "CO": "메탄올",
    "ClCCl": "다이클로로메탄", "ClC(Cl)Cl": "클로로포름",
    "COCCO": "2-메톡시에탄올", "CCOC(C)=O": "에틸아세테이트",
    "O": "물", "CCCCO": "n-뷰탄올", "COCCOC": "DME", "ClCCCl": "1,2-다이클로로에탄",
    "COc1ccccc1": "아니솔",
    # 염기 / 시약
    "CCN(C(C)C)C(C)C": "DIPEA", "CCN(CC)CC": "트라이에틸아민",
    "Cc1ccc(S(=O)(=O)O)cc1": "p-TsOH", "[H-].[Na+]": "수소화나트륨(NaH)",
    "O=C([O-])[O-].[K+].[K+]": "탄산칼륨", "O=C([O-])[O-].[Cs+].[Cs+]": "탄산세슘",
    "O=C([O-])[O-].[Na+].[Na+]": "탄산나트륨",
    "CC(=O)[O-].[K+]": "아세트산칼륨",
    "O=P([O-])([O-])[O-].[K+].[K+].[K+]": "인산칼륨",
    "[Na+].[OH-]": "수산화나트륨", "O=C([O-])O.[Na+]": "탄산수소나트륨",
    "C[Al](C)C": "트라이메틸알루미늄(AlMe3)",
    "C[Si](C)(C)[N-][Si](C)(C)C.[Na+]": "NaHMDS",
    "C[Si](C)(C)[N-][Si](C)(C)C.[Li+]": "LiHMDS",
    "CC(C)[Mg]Cl": "아이소프로필마그네슘클로라이드",
    "C[O-].[Na+]": "소듐메톡사이드", "[Na]": "금속 나트륨",
    "CN(C)C(On1nnc2cccnc21)=[N+](C)C.F[P-](F)(F)(F)(F)F": "HATU",
    "O=C(n1ccnc1)n1ccnc1": "CDI", "CCN=C=NCCCN(C)C": "EDC",
    "C(=NC1CCCCC1)=NC1CCCCC1": "DCC",
    "O=S(Cl)Cl": "염화티오닐(SOCl2)", "O=C(Cl)C(=O)Cl": "옥살릴클로라이드",
    "CCOC(=O)Cl": "에틸클로로포메이트",
    "O=C(O)C(F)(F)F": "TFA", "Cl": "염산",
    "CN(C)c1ccncc1": "DMAP",
    "O=S([O-])([O-])=S.[Na+].[Na+]": "티오황산나트륨",
    "O=S([O-])[O-].[Na+].[Na+]": "아황산나트륨",
    "[Cl-].[NH4+]": "염화암모늄",
    # 리간드 / 촉매
    "CC1(C)c2cccc(P(c3ccccc3)c3ccccc3)c2Oc2c(P(c3ccccc3)c3ccccc3)cccc21": "Xantphos",
    "COc1cccc(OC)c1-c1ccccc1P(C1CCCCC1)C1CCCCC1": "SPhos",
    "c1ccc([P](c2ccccc2)(c2ccccc2)[Pd]([P](c2ccccc2)(c2ccccc2)c2ccccc2)([P](c2ccccc2)(c2ccccc2)c2ccccc2)[P](c2ccccc2)(c2ccccc2)c2ccccc2)cc1": "Pd(PPh3)4",
}

RXN_LABEL = {
    "Clc1nccc": "SNAr (염소 이탈기)",
    "CS(=O)c1nccc": "SNAr (설폭사이드 이탈기)",
    "CS(=O)(=O)c1nccc": "SNAr (설폰 이탈기)",
    "CSc1nccc": "싸이오에터 산화 (mCPBA)",
    "Nc1nccc": "Buchwald-Hartwig 아민화",
}


def name(s):
    if not isinstance(s, str) or not s.strip():
        return ""
    return NAMES.get(s.strip(), s.strip())


def label_reaction(rxn):
    reactants = rxn.split(">>")[0]
    for key, lab in RXN_LABEL.items():
        if key in reactants:
            return lab
    if "C(=O)O" in reactants or "COC(=O)" in reactants:
        return "아미드 결합 형성"
    return "기타"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csvfile")
    ap.add_argument("--top", type=int, default=3)
    args = ap.parse_args()

    df = pd.read_csv(args.csvfile)
    df["rxn_smiles"] = df["rxn_smiles"].ffill()
    df["rank"] = df["top-k"].str.replace("top-", "", regex=False).astype(int)

    out = []
    for i, (rxn, g) in enumerate(df.groupby("rxn_smiles", sort=False)):
        lab = label_reaction(rxn)
        for _, r in g[g["rank"] <= args.top].iterrows():
            out.append({
                "반응번호": f"rxn{i:03d}",
                "반응유형": lab,
                "순위": r["rank"],
                "촉매/리간드": name(r.get("catalyst1")),
                "용매1": name(r.get("solvent1")),
                "용매2": name(r.get("solvent2")),
                "시약1": name(r.get("reagent1")),
                "시약2": name(r.get("reagent2")),
                "점수": round(float(r["scores"]), 3),
                "반응SMILES": rxn,
            })

    res = pd.DataFrame(out)
    res.to_csv("conditions_named.csv", index=False)

    pd.set_option("display.max_colwidth", 32)
    pd.set_option("display.width", 200)
    for rno, g in res.groupby("반응번호", sort=False):
        print(f"\n{'='*96}")
        print(f"{rno}  —  {g['반응유형'].iloc[0]}")
        print(f"{'='*96}")
        print(g[["순위", "촉매/리간드", "용매1", "용매2", "시약1", "시약2", "점수"]]
              .to_string(index=False))
    print(f"\n\nconditions_named.csv 저장 ({len(res)}행)")


if __name__ == "__main__":
    main()
