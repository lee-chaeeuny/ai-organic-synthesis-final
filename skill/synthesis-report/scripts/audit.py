# -*- coding: utf-8 -*-
"""보고서 합격 기준 채점표. 실패 0 이면 제출 가능하다."""
import argparse, csv, re, sys
from pathlib import Path


def forms(v):
    v = (v or "").strip()
    out = {v}
    try:
        f = float(v)
        out |= {f"{f:g}", f"{f:.2f}", f"{f:.1f}"}
    except ValueError:
        pass
    return {x for x in out if x}


def has(t, v):
    return any(f in t for f in forms(v))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--report", required=True)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--pages", type=int, default=0, help="PDF 쪽수를 알면 넣는다")
    a = ap.parse_args()

    text = Path(a.report).read_text(encoding="utf-8")
    T = Path(a.dir) / "tables"

    def rd(n):
        p = T / n
        return list(csv.DictReader(p.open(encoding="utf-8-sig"))) if p.exists() else []

    rows = []

    def chk(cat, name, ok, note=""):
        rows.append((cat, name, bool(ok), note))

    if a.pages:
        chk("형식", "20쪽 이하", a.pages <= 20, f"{a.pages}쪽")

    chk("공지 필수", "물질 선정 이유", "선정한 이유" in text or "선정 이유" in text)
    chk("공지 필수", "합성 경로 결과", "채택" in text and "경로" in text)
    chk("공지 필수", "합성 조건 결과", "ASKCOS" in text and "Parrot" in text)
    chk("공지 필수", "산출율 결과", "Yield-BERT" in text and "DRFP" in text)
    chk("공지 필수", "성능과 한계점", "한계" in text)
    chk("공지 필수", "예측 실패 사례", "적용 불가" in text or "적용하지 못" in text)

    ra = rd("route_alternatives.csv")
    if ra:
        vals = {x.get("score", "").strip() for x in ra if x.get("score", "").strip()}
        hit = sum(text.count(v) for v in vals)
        chk("배점1 다양성", f"경로 대안 {len(ra)}건 표", hit >= len(ra) * 0.6,
            f"점수 {hit}회 등장, {int(len(ra) * 0.6)}회 이상 필요")

    ar = rd("all_reactions.csv")
    if ar and "yieldbert_raw_percent" in ar[0]:
        miss = [x["id"] for x in ar if not has(text, x.get("yieldbert_raw_percent"))]
        chk("배점1 다양성", f"전체 반응 {len(ar)}건 원시 출력", not miss, f"빠짐 {miss}")

    cm = rd("conditions_model_compare.csv")
    if cm and "askcos_temperature_c" in cm[0]:
        n = sum(1 for x in cm if x.get("askcos_temperature_c", "").strip()
                and not has(text, x["askcos_temperature_c"]))
        chk("배점1 다양성", f"조건 후보 {len(cm)}건 온도", n <= 2, f"빠짐 {n}건")

    mc = [x for x in rd("model_checks.csv") if "대조" in (x.get("check") or "")]
    if mc:
        n = sum(1 for x in mc if len((x.get("value") or "").split("/")) >= 2
                and not has(text, x["value"].split("/")[1].strip()))
        chk("배점1 다양성", f"대조군 {len(mc)}행 검증", n == 0, f"빠짐 {n}행")

    for x in ar:
        for m, std in (("drfp", "drfp_tree_std_pp"), ("yieldbert", None)):
            if str(x.get(f"{m}_applicable", "")).strip().lower() != "true":
                continue
            chk("배점1 다양성", f"{x['id']} {m} 예측값 본문",
                has(text, x.get(f"{m}_raw_percent")), x.get(f"{m}_raw_percent"))
            if std:
                chk("배점1 다양성", f"{x['id']} 표준편차 본문",
                    has(text, x.get(std)), x.get(std))

    bs = rd("bond_strategies.csv")
    if bs:
        chk("배점2 가독성", "활성화 전략 소제목", "활성화 전략" in text)

    chk("배점2 가독성", "경로를 구조 그림으로", "경로 0" in text or "경로0" in text)
    chk("배점2 가독성", "표 번호와 제목", bool(re.search(r"표\s*\d+\.", text)))
    chk("배점2 가독성", "절 구성", sum(1 for i in range(1, 10) if f"{i}. " in text) >= 8)

    chk("배점3 재현성", "실행 환경 기록", "AVX" in text)
    chk("배점3 재현성", "가중치 내려받기 기록", "가중치" in text)
    chk("배점3 재현성", "지시문 유출 없음",
        not re.search(r"(쓰지 않는다|넣지 않는다|적는다)\s*$", text, re.M))
    chk("배점3 재현성", "점수 정의 구분", "수율이 아니" in text)

    bad = bool(re.search(r"DRFP[^.]{0,40}전부에 적용할 수 없", text))
    ok_ids = [x["id"] for x in ar if str(x.get("drfp_applicable", "")).lower() == "true"]
    chk("정합성", "적용 건수 모순 없음", not (bad and ok_ids), f"적용 가능 {ok_ids}")
    chk("정합성", "온도 섭씨 표기", "℃" in text or "°C" in text or "섭씨" in text)

    cols = ["route_id", "n_steps", "n_precursors", "n_in_stock", "policy_probability",
            "reaction_class_ko", "yieldbert_raw_percent", "drfp_raw_percent",
            "drfp_tree_std_pp", "yieldbert_applicable", "drfp_applicable",
            "reported_yield_percent", "forward_step", "product_formula", "atoms_lost",
            "reactant_stock", "parrot_components", "askcos_temperature_c",
            "route_index", "critic_notes", "parrot_score", "askcos_score"]
    found = sorted({c for c in cols if c in text})
    chk("배점2 가독성", "표 머리글 한국어", not found,
        f"영어 열 이름 {len(found)}개: {', '.join(found[:4])}")

    files = sorted(set(re.findall(r"[A-Za-z_][\w./-]*\.(?:csv|json)", text)))
    chk("배점2 가독성", "본문에 자료 파일 이름 없음", not files,
        f"{len(files)}개: {', '.join(files[:4])}")

    cat = None
    fail = 0
    for c, n, ok, note in rows:
        if c != cat:
            cat = c
            print(f"[{c}]")
        if not ok:
            fail += 1
        print(f"  {'통과' if ok else '실패'}  {n}" + (f"   ({note})" if note and not ok else ""))
    print("-" * 56)
    print(f"실패 {fail}개 / 전체 {len(rows)}개")
    if fail == 0:
        print("제출 가능")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
