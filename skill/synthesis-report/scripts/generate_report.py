#!/usr/bin/env python
"""SKILL.md 와 results/<이름>/ 을 Solar Pro 4 에 넘겨 report/report.md 를 생성한다.

API 키는 환경변수에서만 읽는다 (UPSTAGE_API_KEY 또는 BAZE_API_KEY).
키를 인자로 받지 않고, 화면이나 파일에 적지 않는다.

실행:
    read -s UPSTAGE_API_KEY && export UPSTAGE_API_KEY
    cd ~/synthesis_project/imatinib-synthesis
    python skill/synthesis-report/scripts/generate_report.py

    # 프롬프트만 확인
    python ... generate_report.py --dry-run
"""
import os
import sys
import json
import time
import argparse
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]                     # imatinib-synthesis/
SKILL_MD = ROOT / "skill" / "synthesis-report" / "SKILL.md"
DEFAULT_BASE = "https://api.upstage.ai/v1"


def read(p, limit=None):
    if not Path(p).exists():
        return None
    t = Path(p).read_text(encoding="utf-8", errors="replace")
    return t[:limit] if limit else t


def api_key():
    for k in ("UPSTAGE_API_KEY", "BAZE_API_KEY"):
        v = os.environ.get(k)
        if v and v.strip():
            return v.strip(), k
    sys.exit("API 키가 없다. 다음을 먼저 실행할 것:\n"
             "  read -s UPSTAGE_API_KEY && export UPSTAGE_API_KEY")


def build_prompt(res_dir, fig_dir):
    skill = read(SKILL_MD)
    if not skill:
        sys.exit("SKILL.md 를 찾지 못했다: %s" % SKILL_MD)

    summary = json.loads(read(res_dir / "summary.json"))
    # 프롬프트에는 표와 판정 근거만 넣는다. 원본은 넣지 않는다.
    slim = {
        "target": summary["target"],
        "route_adopted_steps": summary["route"]["adopted_route_steps"],
        "route_search": summary["route"]["search"],
        "all_reactions_count": summary.get("all_reactions_count"),
        "route_alternatives_count": summary.get("route_alternatives_count"),
        "condition_conflicts": summary.get("condition_conflicts", []),
        "askcos_run": summary.get("askcos_run"),
        "askcos_note": summary["conditions"][list(summary["conditions"])[0]].get("askcos_note")
        if summary.get("conditions") else None,
        "temperature_predicted": bool(
            summary.get("conditions") and
            any(v.get("temperature_predicted") for v in summary["conditions"].values())),
        "yield_checks": summary["yields"]["checks"],
        "derived": summary.get("derived"),
        "yield_per_step": summary["yields"]["per_step"],
        "ranking_permitted": summary["yields"]["ranking_permitted"],
        "synthex": summary.get("synthex"),
        "models": summary.get("models"),
        "environment": summary.get("environment"),
        "names_missing": summary.get("names_missing", []),
    }

    tables = {}
    for f in sorted((res_dir / "tables").glob("*.csv")):
        tables[f.name] = f.read_text(encoding="utf-8-sig")

    figures = sorted(p.name for p in fig_dir.glob("*.png")) if fig_dir.is_dir() else []

    parts = [
        "# 지침 (SKILL.md)\n\n이 지침을 그대로 따른다.\n\n" + skill,
        "\n\n---\n\n# 자료\n",
        "## summary.json (발췌)\n\n```json\n" + json.dumps(slim, ensure_ascii=False, indent=2) + "\n```\n",
    ]
    for name, body in tables.items():
        parts.append("## tables/%s\n\n```csv\n%s```\n" % (name, body))
    for fn, title in (("target_selection.md", "물질 선정 근거"),
                      ("step_notes.md", "단계별 확인 기록"),
                      ("failures.md", "실패·중단 기록")):
        t = read(res_dir / fn)
        if t:
            parts.append("## %s (%s)\n\n%s\n" % (fn, title, t))
    parts.append("## report/figures/ 에 있는 그림\n\n" +
                 "\n".join("- `figures/%s`" % f for f in figures) + "\n")
    parts.append(
        "\n---\n\n# 지시\n\n"
        "위 지침의 '보고서 구성', '문체와 근거', '검산 규칙'을 따라 보고서 본문 전체를 "
        "마크다운으로 작성한다.\n"
        "- 그림은 `![설명](figures/파일명.png)` 형식으로 본문에 넣는다. 위 목록에 없는 그림을 쓰지 않는다.\n"
        "- 표는 마크다운 표로 다시 쓰되 수치는 위 CSV 값 그대로 옮긴다.\n"
        "- 자료에 없는 수치, 이름, 온도, 수율을 만들지 않는다.\n"
        "- 보고서 본문만 출력한다. 설명이나 머리말을 덧붙이지 않는다.\n")
    return "".join(parts)


def call(base, key, model, prompt, reasoning, max_tokens, temperature, timeout):
    """한 번 호출한다. 응답 JSON 을 그대로 돌려준다."""
    body = {
        "model": model,
        "messages": [
            {"role": "system",
             "content": "너는 유기합성 보고서를 쓰는 연구자다. 주어진 자료에 있는 사실만 쓴다."},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    if reasoning and reasoning != "none":
        body["reasoning_effort"] = reasoning
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", "replace")[:600]
        sys.exit("API 오류 %s\n%s" % (e.code, detail))
    except Exception as e:
        sys.exit("요청 실패: %s" % e)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=str(ROOT / "results" / "imatinib"))
    ap.add_argument("--out", default=str(ROOT / "report" / "report.md"))
    ap.add_argument("--base-url", default=os.environ.get("UPSTAGE_BASE_URL", DEFAULT_BASE))
    ap.add_argument("--model", default="solar-pro4")
    ap.add_argument("--reasoning", default="max",
                    choices=["none", "minimal", "low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--max-tokens", type=int, default=64000)
    ap.add_argument("--temperature", type=float, default=0.2)
    ap.add_argument("--timeout", type=int, default=1800)
    ap.add_argument("--retries", type=int, default=2, help="같은 설정으로 다시 시도할 횟수")
    ap.add_argument("--fallback-reasoning", default="high",
                    help="빈 응답이 이어지면 낮춰서 다시 시도할 값. 끄려면 빈 문자열")
    ap.add_argument("--dry-run", action="store_true", help="프롬프트만 저장하고 끝낸다")
    args = ap.parse_args()

    res_dir = Path(args.dir)
    fig_dir = ROOT / "report" / "figures"
    if not (res_dir / "summary.json").exists():
        sys.exit("summary.json 이 없다. 먼저 collect_results.py 를 실행할 것: %s" % res_dir)

    prompt = build_prompt(res_dir, fig_dir)
    pchars = len(prompt)
    print("=" * 72)
    print("프롬프트 %d자 (대략 %d토큰)" % (pchars, pchars // 1.6))
    print("모델 %s  reasoning_effort=%s  max_tokens=%d  temperature=%s"
          % (args.model, args.reasoning, args.max_tokens, args.temperature))
    print("접속 %s" % args.base_url)
    print("=" * 72)

    dump = ROOT / "report" / "_prompt.md"
    dump.parent.mkdir(parents=True, exist_ok=True)
    dump.write_text(prompt, encoding="utf-8")
    print("프롬프트 저장:", dump.relative_to(ROOT))
    if args.dry_run:
        return

    key, src = api_key()
    print("키 출처: 환경변수 %s" % src)

    efforts = [args.reasoning]
    if args.fallback_reasoning and args.reasoning != args.fallback_reasoning:
        efforts.append(args.fallback_reasoning)

    text, data, dt, used = "", None, 0.0, args.reasoning
    attempt = 0
    for eff in efforts:
        for k in range(args.retries):
            attempt += 1
            print("\n[%d] 생성 중 ... reasoning_effort=%s" % (attempt, eff))
            t0 = time.time()
            data = call(args.base_url, key, args.model, prompt,
                        eff, args.max_tokens, args.temperature, args.timeout)
            dt = time.time() - t0
            ch = (data.get("choices") or [{}])[0]
            msg = ch.get("message") or {}
            text = (msg.get("content") or "").strip()
            if text:
                used = eff
                break
            # 진단: 무엇이 비었는지 그대로 보여준다
            u = data.get("usage") or {}
            rsn = msg.get("reasoning")
            print("   빈 응답 (%.0f초). finish_reason=%s, message 키=%s"
                  % (dt, ch.get("finish_reason"), sorted(msg.keys())))
            print("   토큰: 입력 %s / 출력 %s" %
                  (u.get("prompt_tokens"), u.get("completion_tokens")))
            if rsn:
                print("   reasoning 길이 %d자, 앞부분: %s" % (len(rsn), rsn[:200].replace("\n", " ")))
            time.sleep(3)
        if text:
            break

    if not text:
        sys.exit("여러 번 시도했으나 본문이 비어 있다. report.md 는 건드리지 않았다.\n"
                 "  --reasoning high 로 낮추거나 --max-tokens 를 줄여 다시 시도할 것.")
    args.reasoning = used

    ch = (data.get("choices") or [{}])[0]
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")

    usage = data.get("usage") or {}
    meta = {
        "model_requested": args.model,
        "model_returned": data.get("model"),
        "reasoning_effort": args.reasoning,
        "max_tokens": args.max_tokens,
        "temperature": args.temperature,
        "base_url": args.base_url,
        "finish_reason": ch.get("finish_reason"),
        "usage": usage,
        "prompt_chars": pchars,
        "elapsed_sec": round(dt, 1),
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    (ROOT / "report" / "generation_metadata.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    words = len(text.split())
    print("\n" + "=" * 72)
    print("완료  %.0f초" % dt)
    print("응답 모델 : %s" % data.get("model"))
    print("종료 사유 : %s" % ch.get("finish_reason"))
    print("토큰      : 입력 %s / 출력 %s" %
          (usage.get("prompt_tokens"), usage.get("completion_tokens")))
    print("분량      : %d자, 약 %d단어" % (len(text), words))
    print("=" * 72)
    print("저장:", out.relative_to(ROOT))
    print("     report/generation_metadata.json")
    print("\n다음: python skill/synthesis-report/scripts/check_numbers.py "
          "--report report/report.md --dir results/imatinib")


if __name__ == "__main__":
    main()
