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
# 글을 쓰는 행위를 가리키는 어미만 잡는다.
# 사실을 서술한 부정문("온도를 예측하지 않는다")은 지시문이 아니므로 넣지 않는다.
IMPERATIVE = re.compile(
    r"(해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다"
    r"|쓰지 않는다|적지 않는다|옮기지 않는다|붙이지 않는다|나열하지 않는다"
    r"|기재하지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다"
    r"|쓰지 말고|적지 말고|쓰면 안 된다"
    r"|따로 적는다|로 적는다|차이로 적는다|기재한다|표에 넣는다|로 보고한다)\s*[.。]?\s*$")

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



NOT_RUN = re.compile(r"(실행하지\s*않|실행되지\s*않|미실행|실행을\s*완료하지\s*못"
                     r"|추론을\s*수행하지\s*못|실행하지\s*못|수행하지\s*못)")

def executed_mismatch(lines, res_dir):
    """summary.json 의 models.executed 와 보고서 문장이 어긋나는 곳을 찾는다.

    "실행하지 않았다" 같은 표현 바로 앞에 있는 모델 이름을 그 문장의 주어로 본다.
    한 줄에 여러 모델이 나열될 수 있으므로 가장 가까운 이름만 본다.
    """
    p = Path(res_dir) / "summary.json"
    if not p.exists():
        return []
    try:
        models = json.loads(p.read_text(encoding="utf-8")).get("models", {})
    except Exception:
        return []
    # 이름 -> executed. 괄호 앞 짧은 이름도 같이 넣는다.
    flags = {}
    for name, info in models.items():
        short = name.split("(")[0].strip()
        for n in {name, short, short.split()[0]}:
            if len(n) >= 4:
                flags[n] = bool(info.get("executed"))
    out = []
    for no, line in enumerate(lines, 1):
        stripped = line.strip()
        if stripped.startswith("|") and NOT_RUN.search(line):
            # 표 행은 첫 칸을 그 행의 주어로 본다
            cells = [c.strip() for c in stripped.strip("|").split("|")]
            subject = cells[0] if cells else ""
            hit = None
            for n, ex in flags.items():
                if n in subject:
                    if hit is None or len(n) > len(hit):
                        hit = n
            if hit:
                if flags[hit]:
                    out.append((no, "실행 여부 모순",
                                f"{hit} 는 executed=true 인데 표에 실행하지 않았다고 적혔다"))
                continue
        for m in NOT_RUN.finditer(line):
            head = line[:m.start()]
            best, bestpos = None, -1
            for n, ex in flags.items():
                i = head.rfind(n)
                if i > bestpos:
                    best, bestpos = n, i
            if best is None or bestpos < 0:
                continue
            if m.start() - (bestpos + len(best)) > 80:
                continue          # 너무 멀면 다른 문장이다
            if flags[best]:
                out.append((no, "실행 여부 모순",
                            f"{best} 는 executed=true 인데 실행하지 않았다고 적혔다"))
            break
    return out


ALL_NONE = re.compile(r"(전부|모두|9건\s*전부|전\s*반응).{0,24}?적용.{0,12}?(불가|할\s*수\s*없|되지\s*않|못)")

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
        sents = [s for s in re.split(r'(?<=\uB2E4[.])\s*', line) if s.strip()]
        if not sents:
            sents = [line]
        for names, ok in targets:
            hit = False
            for i, s in enumerate(sents):
                if not ALL_NONE.search(s):
                    continue
                if not any(nm in s for nm in names):
                    continue
                ctx = (sents[i - 1] if i else '') + ' ' + s
                ids = re.findall(r'rxn\d{3}', ctx)
                if ids and not any(x in ids for x in ok):
                    continue
                hit = True
            if hit:
                out.append((no, "적용 판정 모순",
                            "%s 는 표에서 %s 에 적용 가능인데 전부 적용 불가라고 적혔다"
                            % (names[0], ", ".join(ok))))
                break
    return out


REQUIRED_HEADINGS = [("활성화 전략", "4절: 같은 결합에 대한 서로 다른 활성화 전략")]

def missing_sections(lines):
    body = "\n".join(lines)
    return [(0, "빠진 항목", "%s 가 보고서에 없다" % label)
            for key, label in REQUIRED_HEADINGS if key not in body]


def agreement_count(lines, res_dir):
    """두 모델이 같은 성분을 낸 반응을 몇 건이나 짚었는지 본다."""
    p = Path(res_dir) / "tables" / "conditions_model_compare.csv"
    if not p.exists():
        return []
    import csv as _csv
    entry = re.compile(r",\s*(?=(?:용매|시약|촉매)\d*\s*:)")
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

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--report", required=True, type=Path)
    ap.add_argument("--dir", required=True, type=Path)
    args = ap.parse_args()

    ref_urls, ref_names = load_reference_strings(args.dir)
    lines = args.report.read_text(encoding="utf-8").splitlines()
    bad = list(executed_mismatch(lines, args.dir))
    bad += applicable_mismatch(lines, args.dir)
    bad += missing_sections(lines)
    bad += agreement_count(lines, args.dir)

    for no, raw in enumerate(lines, 1):
        line = raw.strip()

        for u in URL.findall(line):
            u = u.rstrip('.,;"\'')
            if u not in ref_urls:
                near = [r for r in ref_urls if r.split("/")[-1] == u.split("/")[-1]]
                hint = ("  원본: %s" % near[0]) if near else "  원본 기록에 없는 주소"
                bad.append((no, "URL 불일치", u + hint))

        # 표 칸으로 쪼갠 뒤, 각 칸을 다시 문장으로 쪼개 문장 끝마다 본다.
        # 지침 문장이 문단 가운데 섞여 있어도 잡기 위해서다.
        found = False
        for cell in (c.strip() for c in line.split("|")):
            if not cell:
                continue
            for sent in re.split(r"(?<=[.。])\s+", cell):
                sent = sent.strip()
                if sent and IMPERATIVE.search(sent):
                    bad.append((no, "지침 문장", sent[:70]))
                    found = True
                    break
            if found:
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
    # 본문에 온전히 들어 있는 이름을 먼저 가린다.
    # 그래야 '...벤조에이트' 안에 든 '...벤조산' 의 앞부분을
    # 잘린 이름으로 잘못 잡지 않는다.
    masked = body
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) >= 8 and sq in masked:
            masked = masked.replace(sq, "\u0000" * len(sq))
    for n in sorted(ref_names, key=len, reverse=True):
        sq = squash(n)
        if len(sq) < 8 or sq in body:
            continue
        head = sq[:len(sq) // 2]
        if head in masked:
            bad.append((0, "이름 철자", "'%s' 의 앞부분만 본문에 있다. 철자 확인" % n))

    print("검사 줄 %d개, 지적 %d개" % (len(lines), len(bad)))
    for no, kind, msg in bad:
        print("  %s  [%s] %s" % (("%d줄" % no) if no else "   -", kind, msg))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
