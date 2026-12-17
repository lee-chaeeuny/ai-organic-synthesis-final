# -*- coding: utf-8 -*-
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
