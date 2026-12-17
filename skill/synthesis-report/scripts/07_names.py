#!/usr/bin/env python
"""경로에 나오는 화합물 이름을 PubChem 으로 확인해 names.json 을 만든다.

예시 SKILL: "names.json — 화합물·반응 유형 이름. 검증된 이름만 넣는다."
            "이름을 새로 지어내지 않는다."

구조(SMILES)로 PubChem 을 조회해 CID 와 IUPAC 이름을 받아 근거로 남기고,
한글 이름은 아래 KO 표의 값만 쓴다. 조회에 실패하거나 표에 없으면 null 로 두고
missing 목록에 남긴다.

실행 (rxn-env):
    conda activate rxn-env
    cd ~/synthesis_project/imatinib-synthesis/scripts
    python 07_names.py

출력: ../data/names.json
"""
import os
import csv
import json
import time
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RXNS = os.path.join(ROOT, "data", "routes", "reactions_forward.csv")
COND = os.path.join(ROOT, "data", "conditions", "imatinib_conditions.csv")
NAMED = os.path.join(ROOT, "data", "conditions", "conditions_named.csv")
TARGET = os.path.join(ROOT, "data", "targets", "imatinib.smi")
OUTP = os.path.join(ROOT, "data", "names.json")

PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/smiles/property/IUPACName,MolecularFormula,Title/JSON"

# 한글 이름: 구조에서 읽은 통용명. PubChem 조회 결과와 함께 기록해 대조할 수 있게 한다.
KO = {
    "CC1=C(C=C(C=C1)NC(=O)C1=CC=C(CN2CCN(C)CC2)C=C1)NC1=NC=CC(=N1)C1=CC=CN=C1": "이매티닙",
    "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1": "이매티닙",
    "Clc1nccc(-c2cccnc2)n1": "2-클로로-4-(피리딘-3-일)피리미딘",
    "CSc1nccc(-c2cccnc2)n1": "2-(메틸설파닐)-4-(피리딘-3-일)피리미딘",
    "CS(=O)c1nccc(-c2cccnc2)n1": "2-(메틸설피닐)-4-(피리딘-3-일)피리미딘",
    "CS(=O)(=O)c1nccc(-c2cccnc2)n1": "2-(메틸설포닐)-4-(피리딘-3-일)피리미딘",
    "Nc1nccc(-c2cccnc2)n1": "4-(피리딘-3-일)피리미딘-2-아민",
    "Cc1ccc(N)cc1N": "4-메틸벤젠-1,3-다이아민",
    "Cc1ccc(N)cc1Br": "3-브로모-4-메틸아닐린",
    "COC(=O)c1ccc(CN2CCN(C)CC2)cc1": "메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트",
    "CN1CCN(Cc2ccc(C(=O)O)cc2)CC1": "4-[(4-메틸피페라진-1-일)메틸]벤조산",
    "O=C(OO)c1cccc(Cl)c1": "3-클로로과벤조산 (mCPBA)",
    "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N": "N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드",
    "Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Br": "N-(3-브로모-4-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드",
    # --- Parrot 4~15순위에 나온 조건 성분 ---
    "C(=NC1CCCCC1)=NC1CCCCC1": "N,N'-다이사이클로헥실카보다이이미드 (DCC)",
    "C1CCOC1": "테트라하이드로퓨란 (THF)",
    "CC(=O)[O-].[K+]": "아세트산칼륨",
    "CC(C)[Mg]Cl": "아이소프로필마그네슘클로라이드",
    "CCCCO": "1-뷰탄올",
    "CCN=C=NCCCN(C)C": "1-에틸-3-(3-다이메틸아미노프로필)카보다이이미드 (EDC)",
    "CCOC(=O)Cl": "에틸 클로로포메이트",
    "CCOC(C)=O": "에틸 아세테이트",
    "CN(C)c1ccncc1": "4-(다이메틸아미노)피리딘 (DMAP)",
    "CO": "메탄올",
    "COCCO": "2-메톡시에탄올",
    "COCCOC": "1,2-다이메톡시에탄 (DME)",
    "COc1cccc(OC)c1-c1ccccc1P(C1CCCCC1)C1CCCCC1": "SPhos",
    "COc1ccccc1": "아니솔",
    "C[O-].[Na+]": "소듐메톡사이드",
    "C[Si](C)(C)[N-][Si](C)(C)C.[Li+]": "리튬 비스(트라이메틸실릴)아마이드 (LiHMDS)",
    "C[Si](C)(C)[N-][Si](C)(C)C.[Na+]": "소듐 비스(트라이메틸실릴)아마이드 (NaHMDS)",
    "Cl": "염화수소 (염산)",
    "ClC(Cl)Cl": "클로로포름",
    "ClCCCl": "1,2-다이클로로에탄",
    "O=C(Cl)C(=O)Cl": "옥살릴 클로라이드",
    "O=C(O)C(F)(F)F": "트라이플루오로아세트산 (TFA)",
    "O=C([O-])O.[Na+]": "탄산수소나트륨",
    "O=C([O-])[O-].[K+].[K+]": "탄산칼륨",
    "O=C([O-])[O-].[Na+].[Na+]": "탄산나트륨",
    "O=C(n1ccnc1)n1ccnc1": "1,1'-카보닐다이이미다졸 (CDI)",
    "O=P([O-])([O-])[O-].[K+].[K+].[K+]": "인산칼륨",
    "O=S([O-])([O-])=S.[Na+].[Na+]": "티오황산나트륨",
    "O=S([O-])[O-].[Na+].[Na+]": "아황산나트륨",
    "[Cl-].[NH4+]": "염화암모늄",
    "[H-].[Na+]": "수소화나트륨 (NaH)",
    "[Na+].[OH-]": "수산화나트륨",
    "[Na]": "소듐 (금속)",
    "c1ccc([P](c2ccccc2)(c2ccccc2)[Pd]([P](c2ccccc2)(c2ccccc2)c2ccccc2)([P](c2ccccc2)(c2ccccc2)c2ccccc2)[P](c2ccccc2)(c2ccccc2)c2ccccc2)cc1": "테트라키스(트라이페닐포스핀)팔라듐(0)",
}

REACTION_KO = {
    "SNAr (염소 이탈기)": "방향족 친핵성 치환 (염소 이탈기)",
    "SNAr (설폭사이드 이탈기)": "방향족 친핵성 치환 (설폭사이드 이탈기)",
    "SNAr (설폰 이탈기)": "방향족 친핵성 치환 (설폰 이탈기)",
    "아미드 결합 형성": "아미드 결합 형성",
    "싸이오에터 산화 (mCPBA)": "싸이오에터 산화",
    "Buchwald-Hartwig 아민화": "Buchwald-Hartwig 아민화",
}


def read_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def pubchem(smiles, tries=3):
    data = urllib.parse.urlencode({"smiles": smiles}).encode()
    for i in range(tries):
        try:
            req = urllib.request.Request(PUG, data=data,
                                         headers={"User-Agent": "synthesis-project/1.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                props = json.loads(r.read().decode())["PropertyTable"]["Properties"][0]
                return {"cid": props.get("CID"),
                        "iupac_name": props.get("IUPACName"),
                        "formula": props.get("MolecularFormula"),
                        "title": props.get("Title")}
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 * (i + 1))
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def main():
    smiles = set()
    for r in read_rows(RXNS):
        left, right = r["reaction_smiles"].split(">>")
        smiles.update(left.split("."))
        smiles.update(right.split("."))
    if os.path.exists(TARGET):
        smiles.add(open(TARGET, encoding="utf-8").read().strip())

    # 조건 성분도 이름이 필요하다
    cond_smiles = set()
    for r in read_rows(COND):
        for k in ("catalyst1", "solvent1", "solvent2", "reagent1", "reagent2"):
            v = (r.get(k) or "").strip()
            if v:
                cond_smiles.add(v)

    # 조건 성분의 한글 이름은 이미 만든 conditions_named.csv 에서 가져온다
    cond_ko = {}
    if os.path.exists(NAMED):
        named = read_rows(NAMED)
        raw = read_rows(COND)
        by_key = {}
        for r in raw:
            by_key.setdefault((r["rxn_smiles"], r["top-k"]), r)
        for n in named:
            key = (n["반응SMILES"], "top-%s" % n["순위"])
            r = by_key.get(key)
            if not r:
                continue
            for col, kcol in (("catalyst1", "촉매/리간드"), ("solvent1", "용매1"),
                              ("solvent2", "용매2"), ("reagent1", "시약1"),
                              ("reagent2", "시약2")):
                s, ko = (r.get(col) or "").strip(), (n.get(kcol) or "").strip()
                if s and ko:
                    cond_ko.setdefault(s, ko)

    print("경로 화합물 %d개, 조건 성분 %d개 조회" % (len(smiles), len(cond_smiles)))
    print("-" * 72)

    compounds, missing = {}, []
    for s in sorted(smiles | cond_smiles):
        ko = KO.get(s) or cond_ko.get(s)
        pc = pubchem(s)
        time.sleep(0.25)
        entry = {"ko": ko, "pubchem": pc,
                 "role": "route" if s in smiles else "condition"}
        compounds[s] = entry
        mark = "  " if ko else "??"
        title = (pc or {}).get("title") or ""
        print("%s %-46s | %-28s %s" % (mark, (ko or "(한글 이름 없음)")[:46], title[:28],
                                       ("CID %s" % pc["cid"]) if pc else "미확인"))
        if not ko:
            missing.append(s)

    out = {
        "source": "구조(SMILES)로 PubChem PUG REST 조회. 한글 이름은 수동 확인본.",
        "retrieved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "compounds": compounds,
        "reaction_classes": REACTION_KO,
        "missing_korean_name": missing,
    }
    json.dump(out, open(OUTP, "w"), ensure_ascii=False, indent=2)

    print("-" * 72)
    ok = sum(1 for v in compounds.values() if v["pubchem"])
    print("PubChem 확인 %d / %d" % (ok, len(compounds)))
    print("한글 이름 없음 %d개" % len(missing))
    for s in missing:
        print("   ", s)
    print("저장:", OUTP)


if __name__ == "__main__":
    main()
