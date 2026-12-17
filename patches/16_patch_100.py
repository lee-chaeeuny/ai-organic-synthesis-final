# -*- coding: utf-8 -*-
"""
SKILL.md 의 ASKCOS 온도 설명에서 근거 없는 어림수를 뺀다.

  check_numbers.py 가 보고서에서 '100' 을 근거 없는 수치로 잡았다.
  SKILL.md 에 들어 있던 어림수 두 개를 보고서가 그대로 옮긴 것이다.
    "켈빈으로 읽으면 전부 영하 100도 아래가 되어 성립하지 않는다"
    "치환과 커플링이 100도 이상으로 나온 것과도 맞는다"
  results/ 어디에도 100 이라는 값이 없다. 숫자를 빼고 비교 표현으로 바꾼다.

  지침 안에 남은 '단위 붙은 숫자' 를 훑어 같은 함정이 또 있는지 본다.

  원문은 SKILL.md.bak 으로 남긴다.
"""
import os, re, sys, shutil

P = "skill/synthesis-report/SKILL.md"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
s = open(P, encoding="utf-8").read()

EDITS = [
 ("켈빈으로 읽으면 전부 영하 100도 아래가 되어 성립하지 않는다",
  "켈빈으로 읽으면 전부 영하가 되어 성립하지 않는다"),
 ("산화 반응이 상온 부근, 아미드 결합이 상온, 치환과 커플링이 100도 이상으로 나온 것과도 맞는다.",
  "산화 반응과 아미드 결합이 낮은 쪽에, 치환과 커플링이 높은 쪽에 놓인 것과도 맞는다. 설명할 때 자료에 없는 어림수를 끌어오지 말고 표에 있는 값만 쓴다."),
]

applied = 0
for o, n in EDITS:
    if o in s:
        s = s.replace(o, n, 1); applied += 1

if applied == 0:
    if "자료에 없는 어림수를 끌어오지" in s and "영하가 되어" in s:
        print("이미 수정된 파일이다.")
    else:
        sys.exit("찾을 문장이 없다. 아무것도 바꾸지 않는다.")
else:
    shutil.copy2(P, P + ".bak")
    open(P, "w", encoding="utf-8").write(s)
    print(f"SKILL.md {applied}곳 수정 완료")

# ------------------------------------------------------------------ 점검
s2 = open(P, encoding="utf-8").read()
# 실제 자료에 있는 값과 설정값만 허용한다
allowed = {"0","1","2","3","4","5","6","7","8","9","10","11","12","15","20",
           "21","22","23","24","64000","273.15","17.9","159.8","9901",
           "2.7","500","577","225","1000","2048","300","4.14","0.9497",
           "20.82","0.2348","51.32","24.75","25.59","31.26","27.56"}
hits = []
for no, line in enumerate(s2.splitlines(), 1):
    for m in re.finditer(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(도|%p|%|°C)(?![\w])", line):
        if m.group(1) not in allowed:
            hits.append((no, m.group(0), line.strip()[:60]))
print("\n지침에 남은 단위 붙은 숫자 (보고서가 베낄 수 있는 어림수)")
if hits:
    for no, a, b in hits:
        print(f"  {no}줄  {a:10s} {b}")
else:
    print("  없음")
