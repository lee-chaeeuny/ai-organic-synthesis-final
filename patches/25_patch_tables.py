# -*- coding: utf-8 -*-
"""빠진 표를 되살린다.

15번 패치로 '표 줄여'를 시켰더니 중복이 아닌 표까지 잘려 나갔다.
18쪽 판에는 있었으나 14쪽 판에서 사라진 것:
  - 경로 대안 8건 표        (채점표 1번 '합성 정보 다양성'에 직결)
  - 전체 9건 원시 출력 표
  - Yield-BERT 대조군 12행
  - DRFP 가 유일하게 적용된 rxn006 의 예측값과 표준편차

이 패치가 하는 일
  1) SKILL.md 에 '반드시 들어갈 표' 절을 덧붙인다 (기존 문장은 건드리지 않는다)
  2) check_tables.py 를 새로 만든다 — 위 네 가지가 빠지면 잡아낸다
"""
import csv
from pathlib import Path

SK = Path("skill/synthesis-report/SKILL.md")
SC = Path("skill/synthesis-report/scripts/check_tables.py")

# ---------------------------------------------------------------- 1) SKILL.md
SECTION = """

# 반드시 들어갈 표

분량을 줄일 때 아래 네 가지는 줄이는 대상이 아니다. 하나라도 빠지면
`check_tables.py` 가 잡아낸다. 같은 수치를 두 번 쓰지 말라는 규칙보다 이 규칙이 앞선다.

| 절 | 표 | 자료 | 넣는 방법 |
|---|---|---|---|
| 4 | 경로 대안 전체 | `tables/route_alternatives.csv` | 모든 행을 넣는다. 탐색된 경로가 몇 개든 전부다. 전구체 열을 포함한다 |
| 6 | 전체 반응 원시 출력 | `tables/all_reactions.csv` | 모든 행을 넣는다. 범위만 글로 쓰고 표를 빼면 안 된다 |
| 6 | 대조군 검증 | `tables/model_checks.csv` | `대조` 로 시작하는 행을 전부 넣는다. 요약하지 않는다 |
| 6 | 적용 가능한 반응의 값 | `tables/all_reactions.csv` | 적용 가능이 참인 반응은 예측값과 나무 간 표준편차를 **본문 문장에** 숫자로 적는다 |

마지막 항목을 특히 조심한다. 적용 가능한 반응이 한 건뿐일 때 "적용할 수 있었다" 까지만
쓰고 값을 빼먹기 쉽다. 그 한 건이 이 프로젝트에서 수율 모델이 실제로 동작한 유일한
사례이므로, 숫자가 없으면 결과를 보고하지 않은 것이 된다. 표준편차가 예측값에 맞먹으면
그 사실도 같은 문단에 쓴다.

표에는 번호와 제목을 붙이고(표 1, 표 2 ...), 본문에서 그 번호로 가리킨다.
"""

md = SK.read_text(encoding="utf-8")
if "# 반드시 들어갈 표" in md:
    print("SKILL.md : 이미 있음, 건너뜀")
else:
    SK.write_text(md.rstrip() + SECTION, encoding="utf-8")
    print("SKILL.md : '반드시 들어갈 표' 절 추가")

# ------------------------------------------------------------ 2) check_tables.py
CHECKER = r'''# -*- coding: utf-8 -*-
"""보고서에서 반드시 들어가야 할 표가 빠졌는지 본다.

자료 파일의 값이 보고서 글 안에 실제로 나타나는지 세는 방식이라,
다른 물질로 다시 돌려도 그대로 쓸 수 있다.
"""
import argparse
import csv
import sys
from pathlib import Path


def read(p):
    if not p.exists():
        return []
    return list(csv.DictReader(p.open(encoding="utf-8-sig")))


def forms(v):
    """보고서에 적힐 수 있는 표기들. 53.0 은 53 으로도 적힌다."""
    v = (v or "").strip()
    out = {v}
    try:
        f = float(v)
        out.add(f"{f:g}")
        out.add(f"{f:.2f}")
        out.add(f"{f:.1f}")
    except ValueError:
        pass
    return {x for x in out if x}


def seen(text, v):
    return any(f in text for f in forms(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--dir", required=True)
    a = ap.parse_args()

    text = Path(a.report).read_text(encoding="utf-8")
    t = Path(a.dir) / "tables"
    bad = []

    # 1) 경로 대안 전체
    rows = read(t / "route_alternatives.csv")
    if rows:
        vals = {r.get("score", "").strip() for r in rows if r.get("score", "").strip()}
        hits = sum(text.count(v) for v in vals)
        need = max(2, int(len(rows) * 0.6))
        if hits < need:
            bad.append(
                f"[경로 대안 표 누락] route_alternatives.csv 는 {len(rows)}행인데 "
                f"보고서에서 점수가 {hits}번만 보인다 (최소 {need}번). 4절에 전체 표를 넣어라"
            )

    # 2) 전체 반응 원시 출력
    rows = read(t / "all_reactions.csv")
    if rows and "yieldbert_raw_percent" in (rows[0] or {}):
        miss = [r["id"] for r in rows if not seen(text, r.get("yieldbert_raw_percent"))]
        if len(miss) > len(rows) * 0.2:
            bad.append(
                f"[전체 반응 원시 출력 표 누락] {len(rows)}건 중 {len(miss)}건의 값이 "
                f"보고서에 없다 ({', '.join(miss[:5])}...). 6절에 전체 표를 넣어라"
            )

    # 3) 대조군 검증 행
    rows = [r for r in read(t / "model_checks.csv") if "대조" in (r.get("check") or "")]
    if rows:
        miss = 0
        for r in rows:
            parts = [x.strip() for x in (r.get("value") or "").split("/")]
            if len(parts) >= 2 and not seen(text, parts[1]):
                miss += 1
        if miss > len(rows) * 0.2:
            bad.append(
                f"[대조군 표 누락] 대조군 {len(rows)}행 중 {miss}행의 예측값이 보고서에 없다. "
                f"6절 검증 표에 대조 행을 전부 넣어라"
            )

    # 4) 적용 가능한 반응의 값이 본문에 있는지
    for r in read(t / "all_reactions.csv"):
        for col, std in (("drfp", "drfp_tree_std_pp"), ("yieldbert", None)):
            if str(r.get(f"{col}_applicable", "")).strip().lower() != "true":
                continue
            val = r.get(f"{col}_raw_percent")
            if not seen(text, val):
                bad.append(
                    f"[적용 가능 반응의 값 누락] {r['id']} 는 {col} 적용 가능인데 "
                    f"예측값 {val} 가 보고서에 없다"
                )
            if std and not seen(text, r.get(std)):
                bad.append(
                    f"[적용 가능 반응의 표준편차 누락] {r['id']} 의 나무 간 표준편차 "
                    f"{r.get(std)} 가 보고서에 없다"
                )

    print(f"필수 표 검사, 지적 {len(bad)}개")
    for b in bad:
        print("  " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
'''

SC.write_text(CHECKER, encoding="utf-8")
print(f"{SC} 만듦")
