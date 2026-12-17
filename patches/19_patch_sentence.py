# -*- coding: utf-8 -*-
"""
지침 문장 검사를 줄 끝이 아니라 문장 끝마다 하도록 고친다.

  놓친 사례
    "... 적용 가능한 반응이 한 건이라도 있으면 채택 경로 밖의 반응이라도 6절
     본문에 그 반응과 값을 따로 적는다. rxn006은 DRFP 적용 가능으로 ..."
    지침 문장이 한 문단 가운데 있어서, 줄 끝만 보던 검사가 지나쳤다.

  고치는 방법
    한 줄을 문장으로 쪼갠 뒤 각 문장의 끝을 본다. 표 칸도 같게 처리한다.
    쪼개는 기준은 마침표 뒤의 공백이다. 숫자 안의 점(0.994)은 뒤에 공백이
    없으므로 쪼개지지 않는다.

  원문은 check_text.py.bak 으로 남긴다.
"""
import os, re, sys, shutil

P = "skill/synthesis-report/scripts/check_text.py"
if not os.path.exists(P):
    sys.exit(f"{P} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")
c = open(P, encoding="utf-8").read()

OLD = '''        # 표 칸까지 쪼개서 지침투 문장 검사
        for cell in (c.strip() for c in line.split("|")):
            if cell and IMPERATIVE.search(cell):
                bad.append((no, "지침 문장", cell[:70]))
                break'''

NEW = '''        # 표 칸으로 쪼갠 뒤, 각 칸을 다시 문장으로 쪼개 문장 끝마다 본다.
        # 지침 문장이 문단 가운데 섞여 있어도 잡기 위해서다.
        found = False
        for cell in (c.strip() for c in line.split("|")):
            if not cell:
                continue
            for sent in re.split(r"(?<=[.。])\\s+", cell):
                sent = sent.strip()
                if sent and IMPERATIVE.search(sent):
                    bad.append((no, "지침 문장", sent[:70]))
                    found = True
                    break
            if found:
                break'''

if OLD not in c:
    if "각 칸을 다시 문장으로 쪼개" in c:
        print("이미 수정된 파일이다.")
        sys.exit(0)
    sys.exit("검사 루프를 찾지 못했다. 아무것도 바꾸지 않는다.")

shutil.copy2(P, P + ".bak")
open(P, "w", encoding="utf-8").write(c.replace(OLD, NEW, 1))
print("check_text.py 수정 완료 (문장 단위 검사)")

# ------------------------------------------------------------------ 자가 점검
IMP = re.compile(
    r"(해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다"
    r"|쓰지 않는다|적지 않는다|옮기지 않는다|붙이지 않는다|나열하지 않는다"
    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다)\s*[.。]?\s*$")

def scan(line):
    for cell in (x.strip() for x in line.split("|")):
        if not cell: continue
        for sent in re.split(r"(?<=[.。])\s+", cell):
            if sent.strip() and IMP.search(sent.strip()):
                return sent.strip()[:60]
    return None

cases = [
 ("적용 가능한 반응이 한 건이라도 있으면 채택 경로 밖의 반응이라도 6절 본문에 그 반응과 값을 따로 적는다. rxn006은 DRFP 적용 가능으로 판정되었다.", True,  "문단 가운데 지침"),
 ("폐기된 출력은 보고서에 쓰지 않는다.", True,  "줄 끝 지침"),
 ("최고 정책 확률은 0.994 였다. 전체 고유 반응은 9건이었다.", False, "숫자 안의 점"),
 ("재고에 있다는 기록은 실시간 구매 가능을 뜻하지 않는다.", False, "사실 서술"),
 ("DRFP는 rxn006 한 건에 적용할 수 있었다. 나머지는 적용하지 못했다.", False, "사실 서술 두 문장"),
]
print("\n자가 점검")
ok = True
for t, want, why in cases:
    hit = scan(t)
    got = hit is not None
    good = got == want
    ok = ok and good
    print(f"  [{'통과' if good else '실패'}] {why:16s} {'잡힘' if got else '통과'}  {(hit or t)[:46]}")
print("  전부 통과" if ok else "  경고: 자가 점검 실패. 되돌릴 것.")
if not ok:
    shutil.copy2(P + ".bak", P)
    print("  원문으로 되돌렸다.")
    sys.exit(1)
