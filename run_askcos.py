import json, urllib.request

URL = "http://localhost:9901/api/v1/condition"

RXNS = [
 ("rxn000", "Clc1nccc(-c2cccnc2)n1.Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1"),
 ("rxn001", "Cc1ccc(N)cc1N.COC(=O)c1ccc(CN2CCN(C)CC2)cc1>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N"),
 ("rxn002", "Cc1ccc(N)cc1N.CN1CCN(Cc2ccc(C(=O)O)cc2)CC1>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N"),
 ("rxn003", "CS(=O)c1nccc(-c2cccnc2)n1.Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1"),
 ("rxn004", "O=C(OO)c1cccc(Cl)c1.CSc1nccc(-c2cccnc2)n1>>CS(=O)c1nccc(-c2cccnc2)n1"),
 ("rxn005", "CS(=O)(=O)c1nccc(-c2cccnc2)n1.Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1N>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1"),
 ("rxn006", "Nc1nccc(-c2cccnc2)n1.Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Br>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Nc1nccc(-c2cccnc2)n1"),
 ("rxn007", "Cc1ccc(N)cc1Br.COC(=O)c1ccc(CN2CCN(C)CC2)cc1>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Br"),
 ("rxn008", "Cc1ccc(N)cc1Br.CN1CCN(Cc2ccc(C(=O)O)cc2)CC1>>Cc1ccc(NC(=O)c2ccc(CN3CCN(C)CC3)cc2)cc1Br"),
]

def call(smi):
    body = json.dumps({
        "smiles": smi,
        "n_conditions": 3,
        "with_smiles": False,
        "return_scores": True,
    }).encode()
    req = urllib.request.Request(
        URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.loads(r.read())

out = {}
for rid, smi in RXNS:
    try:
        res = call(smi)
        out[rid] = {"ok": True, "result": res}
        print(f"[OK]   {rid}")
    except Exception as e:
        out[rid] = {"ok": False, "error": f"{type(e).__name__}: {e}"}
        print(f"[FAIL] {rid}  {type(e).__name__}: {e}")

with open("askcos_raw.json", "w") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print("\n저장: askcos_raw.json")
print("\n=== rxn000 응답 미리보기 ===")
print(json.dumps(out["rxn000"], ensure_ascii=False, indent=1)[:1500])