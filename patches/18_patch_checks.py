# -*- coding: utf-8 -*-
"""
검사기 두 곳을 고치고 한 가지를 새로 넣는다.

  1) 이름 철자 검사 오탐
     지금은 이름의 앞 절반이 본문에 있고 전체 이름이 없으면 지적한다.
     '4-[(4-메틸피페라진-1-일)메틸]벤조산' 과
     '메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트' 는 앞부분이 같아서,
     뒤쪽 이름만 본문에 있어도 앞쪽 이름이 잘린 것으로 잡힌다.
     본문에 온전히 들어 있는 이름을 먼저 가린 뒤 조각을 찾게 바꾼다.

  2) 적용 판정 모순 검사 (새로 넣음)
     보고서가 "DRFP도 9건 전부에 적용 불가" 라고 쓰고 바로 다음 문장에서
     "rxn006 은 적용 가능" 이라고 썼다. all_reactions.csv 에는
     drfp_applicable 이 참인 반응이 한 건 있다.
     표의 적용 건수와 어긋나는 '전부 적용 불가' 류 문장을 지적한다.

  3) SKILL.md 에 같은 실수를 막는 예시를 넣는다.

  원문은 각각 .bak 으로 남긴다.
"""
import os, re, sys, shutil

C = "skill/synthesis-report/scripts/check_text.py"
S = "skill/synthesis-report/SKILL.md"
for p in (C, S):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")

c = open(C, encoding="utf-8").read()

# ------------------------------------------------------------------ 1) 이름
OLD_NAME = '''    squash = lambda t: re.sub(r"\\s+", "", t)
    body = squash("\\n".join(lines))
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) < 8 or sq in body:
            continue
        head = sq[:len(sq) // 2]
        if head in body:
            bad.append((0, "이름 철자", "'%s' 의 앞부분만 본문에 있다. 철자 확인" % n))'''

NEW_NAME = '''    squash = lambda t: re.sub(r"\\s+", "", t)
    body = squash("\\n".join(lines))
    # 본문에 온전히 들어 있는 이름을 먼저 가린다.
    # 그래야 '...벤조에이트' 안에 든 '...벤조산' 의 앞부분을
    # 잘린 이름으로 잘못 잡지 않는다.
    masked = body
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) >= 8 and sq in masked:
            masked = masked.replace(sq, "\\u0000" * len(sq))
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) < 8 or sq in body:
            continue
        head = sq[:len(sq) // 2]
        if head in masked:
            bad.append((0, "이름 철자", "'%s' 의 앞부분만 본문에 있다. 철자 확인" % n))'''

if OLD_NAME not in c:
    if "본문에 온전히 들어 있는 이름을 먼저 가린다" in c:
        print("check_text.py 이름 검사는 이미 수정되어 있다.")
    else:
        sys.exit("이름 검사 코드를 찾지 못했다. 아무것도 바꾸지 않는다.")
else:
    c = c.replace(OLD_NAME, NEW_NAME, 1)

# ------------------------------------------------------------------ 2) 적용 판정
if "applicable_mismatch" not in c:
    FUNC = '''

ALL_NONE = re.compile(r"(전부|모두|9건\\s*전부|전\\s*반응).{0,24}?적용.{0,12}?(불가|할\\s*수\\s*없|되지\\s*않|못)")

def applicable_mismatch(lines, res_dir):
    """표의 적용 가능 건수와 어긋나는 '전부 적용 불가' 문장을 찾는다."""
    p = Path(res_dir) / "tables" / "all_reactions.csv"
    if not p.exists():
        return []
    import csv as _csv
    rows = list(_csv.DictReader(p.open(encoding="utf-8-sig")))
    targets = []
    for col, names in (("yieldbert_applicable", ("Yield-BERT", "YieldBERT")),
                       ("drfp_applicable", ("DRFP",))):
        if col not in (rows[0] if rows else {}):
            continue
        ok = [r["id"] for r in rows if str(r.get(col, "")).strip().lower() == "true"]
        if ok:
            targets.append((names, ok))
    out = []
    for no, line in enumerate(lines, 1):
        if not ALL_NONE.search(line):
            continue
        for names, ok in targets:
            if any(nm in line for nm in names):
                out.append((no, "적용 판정 모순",
                            "%s 는 표에서 %s 에 적용 가능인데 전부 적용 불가라고 적혔다"
                            % (names[0], ", ".join(ok))))
                break
    return out
'''
    c = c.replace("\ndef main():", FUNC + "\ndef main():", 1)
    c = c.replace("    bad = list(executed_mismatch(lines, args.dir))",
                  "    bad = list(executed_mismatch(lines, args.dir))\n"
                  "    bad += applicable_mismatch(lines, args.dir)", 1)

shutil.copy2(C, C + ".bak")
open(C, "w", encoding="utf-8").write(c)
print("check_text.py 수정 완료 (이름 오탐 제거 + 적용 판정 모순 검사 추가)")

# ------------------------------------------------------------------ 3) SKILL
s = open(S, encoding="utf-8").read()
ANCHOR = "**셋 다 \"예\"일 때만** 그 값을 수율로 보고한다."
ADD = """**모델별 건수를 먼저 세고 쓴다.** `tables/all_reactions.csv` 의 `yieldbert_applicable` 과 `drfp_applicable` 에서 참인 행을 세어, 그 수와 어긋나지 않게 쓴다. 한 건이라도 참이면 "전부 적용 불가" 라고 쓸 수 없다.

- 나쁜 예: "DRFP도 9건 전부에 적용 불가이다. rxn006은 DRFP 적용 가능으로 표시되었으나, 채택 경로 단계가 아니므로 보고 수율로 쓰지 않는다."
- 좋은 예: "DRFP는 rxn006 한 건에 적용할 수 있었고 나머지 여덟 건은 반응 유형이 학습 범위 밖이어서 적용하지 못했다. rxn006은 채택 경로 밖의 반응이므로 채택 경로의 보고 수율에는 들어가지 않는다."

"""
if "모델별 건수를 먼저 세고 쓴다" in s:
    print("SKILL.md 는 이미 수정되어 있다.")
elif ANCHOR not in s:
    print("경고: SKILL.md 기준 문장을 찾지 못해 예시를 넣지 못했다.")
else:
    shutil.copy2(S, S + ".bak")
    open(S, "w", encoding="utf-8").write(s.replace(ANCHOR, ANCHOR + "\n\n" + ADD, 1))
    print("SKILL.md 에 적용 판정 예시 추가")

# ------------------------------------------------------------------ 자가 점검
print("\n자가 점검")
PAT = re.compile(r"(전부|모두|9건\s*전부|전\s*반응).{0,24}?적용.{0,12}?(불가|할\s*수\s*없|되지\s*않|못)")
for t, want in [
    ("이 프로젝트의 반응 유형은 학습 범위 밖이므로 DRFP도 9건 전부에 적용 불가이다.", True),
    ("Yield-BERT 는 9건 전부에 적용할 수 없었다.", True),
    ("DRFP는 rxn006 한 건에 적용할 수 있었다.", False),
    ("적용 가능한 반응이 한 건 있다.", False),
]:
    got = bool(PAT.search(t))
    print(f"  [{'통과' if got == want else '실패'}] {'잡힘' if got else '통과'}  {t[:46]}")
