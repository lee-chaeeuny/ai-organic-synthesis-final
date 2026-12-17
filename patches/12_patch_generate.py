# -*- coding: utf-8 -*-
"""
generate_report.py 를 ASKCOS 실행 결과에 맞게 고친다.

  고치는 내용
    - temperature_predicted 가 False 로 하드코딩되어 있다.
      summary.json 의 conditions 값에서 읽도록 바꾼다.
    - askcos 항목이 주석 문장 하나만 넘긴다.
      summary.json 의 askcos_run 전체를 함께 넘긴다.

  원문은 generate_report.py.bak 으로 남긴다.
"""
import os, sys, shutil

P = "skill/synthesis-report/scripts/generate_report.py"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
s = open(P, encoding="utf-8").read()

OLD = '''        "askcos": summary["conditions"][list(summary["conditions"])[0]]["askcos_note"]
        if summary.get("conditions") else None,
        "temperature_predicted": False,'''

NEW = '''        "askcos_run": summary.get("askcos_run"),
        "askcos_note": summary["conditions"][list(summary["conditions"])[0]].get("askcos_note")
        if summary.get("conditions") else None,
        "temperature_predicted": bool(
            summary.get("conditions") and
            any(v.get("temperature_predicted") for v in summary["conditions"].values())),'''

if OLD not in s:
    if '"askcos_run"' in s:
        sys.exit("이미 수정된 파일이다. 아무것도 바꾸지 않는다.")
    sys.exit("찾을 문장이 없다. 아무것도 바꾸지 않는다.")

shutil.copy2(P, P + ".bak")
open(P, "w", encoding="utf-8").write(s.replace(OLD, NEW, 1))
print("generate_report.py 수정 완료")
print(f"원문 백업 : {P}.bak")

# 확인
import json
sm = json.load(open("results/imatinib/summary.json", encoding="utf-8"))
tp = bool(sm.get("conditions") and
          any(v.get("temperature_predicted") for v in sm["conditions"].values()))
print(f"\nsummary.json 확인")
print(f"  temperature_predicted : {tp}")
print(f"  askcos_run.executed   : {sm.get('askcos_run', {}).get('executed')}")
print(f"  askcos 들어간 반응     : "
      f"{[k for k, v in sm.get('conditions', {}).items() if v.get('askcos')]}")
