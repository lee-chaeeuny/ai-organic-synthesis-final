# -*- coding: utf-8 -*-
"""
세 가지 문제를 지침과 검사기 양쪽에서 막는다.

  1) 지침 문장 유출 2건
       "낮은 R²를 모델 결함으로 쓰지 말고 자료 성격의 차이로 적는다."
       "적용 가능한 반응이 한 건 이상 있으므로 6절 본문에 예측값을 기재한다."
     어미 '적는다', '기재한다' 가 검사 목록에 없어 지나쳤다.
     어미를 늘리고, 지침 쪽 원문을 베낄 수 없는 형태로 바꾼다.

  2) 4절에서 '같은 결합에 대한 서로 다른 활성화 전략' 항목이 통째로 빠졌다.
     지침에 필수 소제목으로 못박고, 빠지면 검사기가 잡는다.

  3) 두 모델이 같은 성분을 제시한 반응을 하나만 적었다.
     표에는 같은 순위에서 일치한 경우가 여러 건 있다.
     모두 적도록 지침을 고치고, 셋 미만이면 검사기가 잡는다.

  원문은 각각 .bak 으로 남긴다.
"""
import os, re, sys, shutil

C = "skill/synthesis-report/scripts/check_text.py"
S = "skill/synthesis-report/SKILL.md"
for p in (C, S):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")

# ------------------------------------------------------------------ 1) 어미
c = open(C, encoding="utf-8").read()
OLD_PAT = '''    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다)\\s*[.。]?\\s*$")'''
NEW_PAT = '''    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다"
    r"|따로 적는다|로 적는다|차이로 적는다|기재한다|표에 넣는다|로 보고한다)\\s*[.。]?\\s*$")'''
if OLD_PAT in c:
    c = c.replace(OLD_PAT, NEW_PAT, 1)
    print("어미 목록 확장")
elif "차이로 적는다" in c:
    print("어미 목록은 이미 확장되어 있다")
else:
    sys.exit("어미 목록을 찾지 못했다. 아무것도 바꾸지 않는다.")

# ------------------------------------------------------------------ 2,3) 검사
if "missing_sections" not in c:
    FUNC = '''

REQUIRED_HEADINGS = [("활성화 전략", "4절: 같은 결합에 대한 서로 다른 활성화 전략")]

def missing_sections(lines):
    body = "\\n".join(lines)
    return [(0, "빠진 항목", "%s 가 보고서에 없다" % label)
            for key, label in REQUIRED_HEADINGS if key not in body]


def agreement_count(lines, res_dir):
    """두 모델이 같은 성분을 낸 반응을 몇 건이나 짚었는지 본다."""
    p = Path(res_dir) / "tables" / "conditions_model_compare.csv"
    if not p.exists():
        return []
    import csv as _csv
    entry = re.compile(r",\\s*(?=(?:용매|시약|촉매)\\d*\\s*:)")
    def toks(s):
        out = set()
        for part in entry.split(s or ""):
            for t in part.split(":")[-1].split("+"):
                t = t.strip()
                if t:
                    out.add(t)
        return out
    ids = set()
    for r in _csv.DictReader(p.open(encoding="utf-8-sig")):
        pa = toks(r.get("parrot_components"))
        ak = (toks(r.get("askcos_solvent")) | toks(r.get("askcos_reagent"))
              | toks(r.get("askcos_catalyst")))
        if pa & ak:
            ids.add(r["id"])
    if len(ids) < 3:
        return []
    for no, line in enumerate(lines, 1):
        if "같은 성분" in line or "일치한" in line or "모두 제시" in line:
            hit = sum(1 for i in ids if i in line)
            if hit < 3:
                return [(no, "일치 반응 누락",
                         "표에는 %d개 반응(%s)에서 성분이 겹치는데 %d개만 짚었다"
                         % (len(ids), ", ".join(sorted(ids)), hit))]
            return []
    return [(0, "일치 반응 누락",
             "두 모델이 같은 성분을 낸 반응(%s)을 5절에서 짚지 않았다"
             % ", ".join(sorted(ids)))]
'''
    c = c.replace("\ndef main():", FUNC + "\ndef main():", 1)
    c = c.replace("    bad += applicable_mismatch(lines, args.dir)",
                  "    bad += applicable_mismatch(lines, args.dir)\n"
                  "    bad += missing_sections(lines)\n"
                  "    bad += agreement_count(lines, args.dir)", 1)
    print("빠진 항목 검사 + 일치 반응 검사 추가")

shutil.copy2(C, C + ".bak")
open(C, "w", encoding="utf-8").write(c)

# ------------------------------------------------------------------ SKILL
s = open(S, encoding="utf-8").read()
E = [
 ("AstraZeneca 실험노트 자료는 고속 실험 자료보다 반응 공간이 넓어 성능이 크게 낮게 나온다. 낮은 R²를 모델 결함으로 쓰지 말고 자료 성격의 차이로 적는다.",
  "AstraZeneca 실험노트 자료는 고속 실험 자료보다 반응 공간이 넓어 성능이 크게 낮게 나온다. 낮은 R²의 원인은 모델이 아니라 자료의 성격이다."),
 ("6절 본문에 들어갈 항목 (아래는 작성 지시이지 보고서 문장이 아니다. 항목만 보고 내용을 직접 쓴다)",
  "산출율 절에 들어갈 항목 (작성 지시다. 이 표의 글자를 보고서로 옮기지 말고 항목만 보고 내용을 직접 쓴다)"),
 ("| 적용 가능한 반응 ≥ 1건 | 반응 번호 · 예측값 · 표준편차 · 채택 경로 포함 여부. 채택 경로 밖이어도 넣는다. 표에만 두고 넘어가면 빠진 것으로 본다 |",
  "| 적용 가능한 반응 ≥ 1건 | 반응 번호 · 예측값 · 표준편차 · 채택 경로 포함 여부 (채택 경로 밖이어도) |"),
 ("| 4. 합성 경로 예측 결과 | 탐색 통계 / 고유 반응 전체 / 같은 결합에 대한 서로 다른 활성화 전략 / 개별 반응식 /",
  "| 4. 합성 경로 예측 결과 | 탐색 통계 / 고유 반응 전체 / **`### 같은 결합에 대한 서로 다른 활성화 전략` 소제목 필수** (중심 결합을 만드는 서로 다른 반응들을 `all_reactions.csv`에서 묶어 설명한다) / 개별 반응식 /"),
 ("두 모델이 같은 성분을 제시한 반응을 짚는다.",
  "`conditions_model_compare.csv`에서 두 모델이 **같은 순위에서 같은 성분을 낸 반응을 모두** 찾아 적는다. 한 건만 적지 않는다."),
]
miss = [o for o, _ in E if o not in s]
for o, n in E:
    if o in s:
        s = s.replace(o, n, 1)
ANCH = "26. 같은 표를 두 절에 넣지 않았다."
if ANCH in s and "27. 4절에" not in s:
    i = s.index(ANCH)
    j = s.index("\n", i)
    s = s[:j] + ("\n27. 4절에 `같은 결합에 대한 서로 다른 활성화 전략` 소제목이 있다."
                 "\n28. `conditions_model_compare.csv`에서 두 모델 성분이 겹치는 반응이 셋 이상이면, 5절에서 셋 이상을 짚었다.") + s[j:]
shutil.copy2(S, S + ".bak")
open(S, "w", encoding="utf-8").write(s)
print(f"SKILL.md {len(E)-len(miss)}곳 수정 + 검산 규칙 2개")
if miss:
    print("  찾지 못한 문장:")
    for m in miss: print("   -", m[:80])

# ------------------------------------------------------------------ 자가 점검
PAT = re.compile(
    r"(해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다"
    r"|쓰지 않는다|적지 않는다|옮기지 않는다|붙이지 않는다|나열하지 않는다"
    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다"
    r"|따로 적는다|로 적는다|차이로 적는다|기재한다|표에 넣는다|로 보고한다)\s*[.。]?\s*$")
cases = [
 ("낮은 R²를 모델 결함으로 쓰지 말고 자료 성격의 차이로 적는다.", True, "지침"),
 ("적용 가능한 반응이 한 건 이상 있으므로 6절 본문에 예측값을 기재한다.", True, "지침"),
 ("ASKCOS 는 온도를 섭씨로 출력한다.", False, "사실"),
 ("생성된 경로 3건과 Critic 검토는 그대로 보존하였다.", False, "사실"),
 ("낮은 R²의 원인은 모델이 아니라 자료의 성격이다.", False, "사실"),
]
print("\n자가 점검")
ok = True
for t, want, kind in cases:
    got = bool(PAT.search(t)); good = got == want; ok = ok and good
    print(f"  [{'통과' if good else '실패'}] {kind}  {'잡힘' if got else '통과'}  {t[:44]}")
print("  전부 통과" if ok else "  경고: 자가 점검 실패")
