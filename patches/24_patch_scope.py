# -*- coding: utf-8 -*-
"""check_text.py 의 '적용 판정 모순' 검사를 문장 단위 + 범위 인식으로 바꾼다.

현재: 한 줄 안에 모델 이름과 '전부 적용 불가' 표현이 같이 있으면 무조건 지적.
      -> 두 모델을 한 문단에서 비교하면 반드시 오탐.
바꾼 뒤:
  1) 줄을 문장으로 쪼개고, 같은 문장 안에 있을 때만 본다.
  2) 그 문장(과 바로 앞 문장)이 특정 반응 번호로 범위를 한정했고
     그 번호들 중에 실제 적용 가능한 반응이 없으면 지적하지 않는다.
"""
import re
from pathlib import Path

P = Path("skill/synthesis-report/scripts/check_text.py")
src = P.read_text(encoding="utf-8")

OLD = (
    "    out = []\n"
    "    for no, line in enumerate(lines, 1):\n"
    "        if not ALL_NONE.search(line):\n"
    "            continue\n"
    "        for names, ok in targets:\n"
    "            if any(nm in line for nm in names):\n"
)

NEW = (
    "    out = []\n"
    "    for no, line in enumerate(lines, 1):\n"
    "        if not ALL_NONE.search(line):\n"
    "            continue\n"
    "        sents = [s for s in re.split(r'(?<=\\uB2E4[.])\\s*', line) if s.strip()]\n"
    "        if not sents:\n"
    "            sents = [line]\n"
    "        for names, ok in targets:\n"
    "            hit = False\n"
    "            for i, s in enumerate(sents):\n"
    "                if not ALL_NONE.search(s):\n"
    "                    continue\n"
    "                if not any(nm in s for nm in names):\n"
    "                    continue\n"
    "                ctx = (sents[i - 1] if i else '') + ' ' + s\n"
    "                ids = re.findall(r'rxn\\d{3}', ctx)\n"
    "                if ids and not any(x in ids for x in ok):\n"
    "                    continue\n"
    "                hit = True\n"
    "            if hit:\n"
)

if OLD not in src:
    raise SystemExit("[중단] 바꿀 자리를 못 찾음. check_text.py 를 손대지 않았습니다.")

P.write_text(src.replace(OLD, NEW, 1), encoding="utf-8")
print("check_text.py 적용 판정 모순 검사 -> 문장 단위 + 범위 인식으로 교체")

# --- SKILL.md 에 규칙 한 줄 (교수 재현용 기록) ---
S = Path("skill/synthesis-report/SKILL.md")
md = S.read_text(encoding="utf-8")
MARK = "적용 가능 여부를 쓸 때는"
if MARK not in md:
    anchor = "# 미리 계산해 둔 값"
    add = (
        "적용 가능 여부를 쓸 때는 어느 모델 이야기인지 문장마다 분명히 한다. "
        "두 모델을 한 문단에서 비교할 때 한 문장에 한 모델만 넣는다. "
        "특정 반응에만 해당하는 이야기면 그 문장 안에 반응 번호를 적는다.\n\n"
    )
    if anchor in md:
        md = md.replace(anchor, add + anchor, 1)
    else:
        md = md.rstrip() + "\n\n" + add
    S.write_text(md, encoding="utf-8")
    print("SKILL.md 에 적용 판정 서술 규칙 추가")
else:
    print("SKILL.md 규칙 이미 있음")
