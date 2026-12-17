# -*- coding: utf-8 -*-
"""
SKILL.md 의 산출율 보고 규칙을 보고서가 베끼지 못하는 형태로 바꾼다.

  문제
    아래 문장이 그대로 보고서 6절에 옮겨졌다.
      "적용 가능한 반응이 한 건이라도 있으면, 채택 경로 밖의 반응이라도
       6절 본문에 그 반응과 값을 따로 적는다."
    한 문장으로 완결되어 있고 주제가 6절과 같아서, 보고서를 쓰는 모델이
    설명 문장으로 착각하고 복사한다. 좋은 예를 덧붙여도 반복되었다.

  고치는 방법
    완결된 문장을 없애고 '조건 -> 쓸 항목' 목록으로 바꾼다.
    목록은 그대로 옮기면 문장이 되지 않으므로 복사되지 않는다.

  원문은 SKILL.md.bak 으로 남긴다.
"""
import os, re, sys, shutil

P = "skill/synthesis-report/SKILL.md"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
s = open(P, encoding="utf-8").read()

OLD = ''' 적용 가능한 반응이 한 건이라도 있으면, 채택 경로 밖의 반응이라도 **6절 본문에 그 반응과 값을 따로 적는다.** 표 안에만 두고 넘어가지 않는다. 적용 가능한 반응이 하나도 없으면 그 사실을 한 문장으로 쓴다. 하나라도 "아니오"이면 원시 수치는 표에 진단값으로만 두고, 보고 수율은 "예측하지 못함"으로 쓴다. 적용 가능한 경우에도 나무 간 표준편차가 예측값에 맞먹으면 그 사실을 함께 쓴다.'''

NEW = '''6절 본문에 들어갈 항목 (아래는 작성 지시이지 보고서 문장이 아니다. 항목만 보고 내용을 직접 쓴다)

| 상황 | 6절 본문에 넣을 것 |
|---|---|
| 적용 가능한 반응 ≥ 1건 | 반응 번호 · 예측값 · 표준편차 · 채택 경로 포함 여부. 채택 경로 밖이어도 넣는다. 표에만 두고 넘어가면 빠진 것으로 본다 |
| 적용 가능한 반응 0건 | 그 사실 한 문장 |
| 세 조건 중 하나라도 "아니오" | 원시 수치는 표에 진단값으로만. 보고 수율 칸은 "예측하지 못함" |
| 표준편차가 예측값에 맞먹음 | 그 사실을 같은 문단에 |'''

if OLD not in s:
    if "아래는 작성 지시이지 보고서 문장이 아니다" in s:
        print("이미 수정된 파일이다.")
        sys.exit(0)
    sys.exit("찾을 문장이 없다. 아무것도 바꾸지 않는다.")

shutil.copy2(P, P + ".bak")
open(P, "w", encoding="utf-8").write(s.replace(OLD, NEW, 1))
print("SKILL.md 수정 완료 (완결 문장 -> 항목 표)")

# ------------------------------------------------------------------ 점검
s2 = open(P, encoding="utf-8").read()
IMP = re.compile(
    r"(해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다"
    r"|쓰지 않는다|적지 않는다|옮기지 않는다|붙이지 않는다|나열하지 않는다"
    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다)\s*[.。]?\s*$")

# 지침 안에서, 보고서로 복사되면 검사기에 걸릴 '완결 지시 문장' 을 센다.
# 나쁜 예/좋은 예 줄과 문체 규칙 절은 의도된 예시이므로 뺀다.
skip = False
risky = []
for no, line in enumerate(s2.splitlines(), 1):
    t = line.strip()
    if t.startswith("# 문체와 근거"):
        skip = True
    elif t.startswith("# ") and skip:
        skip = False
    if skip or "나쁜 예" in t or "좋은 예" in t or t.startswith("|"):
        continue
    for sent in re.split(r"(?<=[.。])\s+", t):
        sent = sent.strip()
        if len(sent) > 25 and IMP.search(sent):
            risky.append((no, sent[:64]))

print("\n보고서로 새면 검사기에 걸릴 지시 문장")
if risky:
    for no, t in risky:
        print(f"  {no}줄  {t}")
    print(f"  {len(risky)}건. 이 문장들이 보고서에 그대로 나오면 check_text 가 잡는다.")
else:
    print("  없음")
