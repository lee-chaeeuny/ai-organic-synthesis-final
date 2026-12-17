#!/usr/bin/env python
"""보고서의 글자를 검사한다. check_numbers.py 가 잡지 못하는 종류를 본다.

  1. URL 이 원본 기록과 글자 단위로 같은가 (한 글자만 달라도 깨진 링크가 된다)
  2. 화합물 이름이 names.json 의 표기와 같은가
  3. 수율 값에 %p 를 붙이지 않았는가 (수율은 %, 오차가 %p)
  4. 지침 문장이 본문에 섞이지 않았는가
  5. 자료에 없는 근거(문헌·특허 등)를 끌어오지 않았는가
  6. 생성 횟수처럼 자료에 없는 사실을 적지 않았는가

표준 라이브러리만 쓴다.

사용: python check_text.py --report report/report.md --dir results/imatinib
"""
import re
import csv
import sys
import json
import argparse
from pathlib import Path

URL = re.compile(r"https?://[^\s)\]|,\"'<>]+")

# 본문에 있으면 안 되는 지침투 문장 끝
IMPERATIVE = re.compile(
    r"(하지 않는다|해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다|쓰지 않는다"
    r"|적지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다)\s*[.。]?\s*$")

# 자료 밖 지식
OUTSIDE = ["문헌에", "문헌상", "알려져 있다", "보고된 바", "일반적으로 쓰이", "통상적으로",
           "특허에 따르면", "선행 연구", "교과서"]

YIELD_PP = re.compile(r"(?<![\w가-힣])(수율|예측값|원시값|원시 예측값)[^.\n]{0,40}?\d+\.?\d*%p")
COUNT_CLAIM = re.compile(r"(한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|\d+)\s*번\s*(생성|실행|작성)")


def load_reference_strings(root):
    """원본 기록에 있는 URL 과 화합물 이름을 모은다."""
    urls, names = set(), set()
    for p in Path(root).rglob("*"):
        if not p.is_file() or p.suffix.lower() not in {".json", ".csv", ".md", ".txt"}:
            continue
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        urls |= {u.rstrip('.,;"\'') for u in URL.findall(text)}
    npath = Path(root) / "names.json"
    if npath.exists():
        d = json.loads(npath.read_text(encoding="utf-8"))
        for v in d.get("compounds", {}).values():
            if v.get("ko"):
                names.add(v["ko"])
    return urls, names


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--dir", required=True, type=Path)
    args = ap.parse_args()

    ref_urls, ref_names = load_reference_strings(args.dir)
    lines = args.report.read_text(encoding="utf-8").splitlines()
    bad = []

    for no, raw in enumerate(lines, 1):
        line = raw.strip()

        for u in URL.findall(line):
            u = u.rstrip('.,;"\'')
            if u not in ref_urls:
                near = [r for r in ref_urls if r.split("/")[-1] == u.split("/")[-1]]
                hint = ("  원본: %s" % near[0]) if near else "  원본 기록에 없는 주소"
                bad.append((no, "URL 불일치", u + hint))

        # 표 칸까지 쪼개서 지침투 문장 검사
        for cell in (c.strip() for c in line.split("|")):
            if cell and IMPERATIVE.search(cell):
                bad.append((no, "지침 문장", cell[:70]))
                break

        for w in OUTSIDE:
            if w in line:
                bad.append((no, "자료 밖 근거", w + " ← " + line[:60]))
                break

        if YIELD_PP.search(line):
            bad.append((no, "단위", "수율에 %p 를 붙였다 (수율은 %, 오차가 %p)"))

        m = COUNT_CLAIM.search(line)
        if m:
            bad.append((no, "확인 불가", m.group(0) + " ← 자료에 없는 횟수"))

    # 화합물 이름: 원본에 비슷한 이름이 있는데 철자가 다른 경우
    # 띄어쓰기 차이는 같은 이름으로 본다
    squash = lambda t: re.sub(r"\s+", "", t)
    body = squash("\n".join(lines))
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) < 8 or sq in body:
            continue
        head = sq[:len(sq) // 2]
        if head in body:
            bad.append((0, "이름 철자", "'%s' 의 앞부분만 본문에 있다. 철자 확인" % n))

    print("검사 줄 %d개, 지적 %d개" % (len(lines), len(bad)))
    for no, kind, msg in bad:
        print("  %s  [%s] %s" % (("%d줄" % no) if no else "   -", kind, msg))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
