#!/usr/bin/env python
"""
solar pro4 에 SKILL.md 와 data/ 를 넣어 보고서를 생성한다.

준비 (덕성여대 AIMy / BAZE 게이트웨이):
    export BAZE_API_KEY="발급받은_키"

개인 Upstage 계정을 쓰는 경우:
    export BAZE_API_KEY="업스테이지_키"
    python generate_report.py --base-url https://api.upstage.ai/v1

모델 이름 확인:
    python generate_report.py --list-models

보고서 생성:
    python generate_report.py
    python generate_report.py --model solar-pro4        # 모델 지정
    python generate_report.py --out report/report_v2.md # 파일명 지정

출력: report/report.md
"""
import os
import sys
import json
import glob
import argparse
import urllib.request
import urllib.error

BASE_DEFAULT = "https://factchat-cloud.mindlogic.ai/v1/gateway"
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, ".."))   # scripts/ 의 상위 = 저장소 루트

# 프롬프트에 넣을 파일 (저장소 루트 기준)
DATA_FILES = [
    "data/targets/TARGET_SELECTION.md",
    "data/routes/routes_summary.csv",
    "data/routes/reactions_forward.csv",
    "data/conditions/conditions_named.csv",
    "data/yields/yields_predicted.csv",
]


def api(path, payload=None, key=None, base=None, timeout=600):
    url = f"{base or BASE_DEFAULT}{path}"
    headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers,
                                 method="POST" if data else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:500]
        sys.exit(f"API 오류 {e.code}: {body}")
    except Exception as e:
        sys.exit(f"요청 실패: {type(e).__name__}: {e}")


def read(rel):
    p = os.path.join(REPO, rel)
    if not os.path.exists(p):
        return None
    return open(p, encoding="utf-8").read()


def build_prompt():
    skill = read("skill/SKILL.md")
    if skill is None:
        sys.exit("skill/SKILL.md 를 찾을 수 없다.")

    parts = ["# 작성 지시서 (SKILL.md)\n", skill, "\n\n# 입력 데이터\n"]
    missing = []
    for rel in DATA_FILES:
        c = read(rel)
        if c is None:
            missing.append(rel)
            continue
        parts.append(f"\n## 파일: {rel}\n```\n{c}\n```\n")

    figs = sorted(os.path.basename(f) for f in
                  glob.glob(os.path.join(REPO, "data/figures/*.png")))
    parts.append("\n## 사용 가능한 그림 (data/figures/)\n")
    parts.append("\n".join(f"- {f}" for f in figs))

    sx = os.path.join(REPO, "data/routes/synthex_imatinib")
    if os.path.isdir(sx):
        names = sorted(os.listdir(sx))
        parts.append(f"\n\n## SynthEx 출력 파일: {', '.join(names)}\n")
        for n in names:
            if n.endswith(".json"):
                try:
                    c = open(os.path.join(sx, n), encoding="utf-8").read()
                    if len(c) < 40000:
                        parts.append(f"\n### {n}\n```json\n{c}\n```\n")
                except Exception:
                    pass
    else:
        missing.append("data/routes/synthex_imatinib (SynthEx 미실행)")

    if missing:
        parts.append("\n\n## 결과가 없는 항목 (보고서에 '미수행'으로 명시할 것)\n")
        parts.append("\n".join(f"- {m}" for m in missing))

    parts.append(
        "\n\n---\n\n위 지시서를 그대로 따라 보고서 전문을 작성하라. "
        "마크다운으로 출력하고, 그림은 `![설명](data/figures/파일명.png)` 형식으로 삽입하라. "
        "지시서 외의 설명이나 머리말을 덧붙이지 마라."
    )
    return "".join(parts), missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="solar-pro4")
    ap.add_argument("--out", default="report/report.md")
    ap.add_argument("--list-models", action="store_true")
    ap.add_argument("--temperature", type=float, default=0.3)
    ap.add_argument("--base-url", default=BASE_DEFAULT)
    args = ap.parse_args()

    key = os.environ.get("BAZE_API_KEY") or os.environ.get("UPSTAGE_API_KEY")
    if not key:
        sys.exit("BAZE_API_KEY 환경변수가 없다.\n"
                 '  export BAZE_API_KEY="발급받은_키"')
    print(f"접속 주소: {args.base_url}")

    if args.list_models:
        r = api("/models/", key=key, base=args.base_url)
        print("사용 가능한 모델:")
        for m in r.get("data", []):
            print("  " + m.get("id", "?"))
        return

    prompt, missing = build_prompt()
    print(f"프롬프트 길이: {len(prompt):,}자")
    if missing:
        print("결과 없는 항목:")
        for m in missing:
            print(f"  - {m}")

    print(f"\n{args.model} 호출 중... (수 분 걸릴 수 있음)")
    r = api("/chat/completions", {
        "model": args.model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": args.temperature,
    }, key=key, base=args.base_url)

    text = r["choices"][0]["message"]["content"]
    out = os.path.join(REPO, args.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write(text)

    usage = r.get("usage", {})
    print(f"\n완료: {args.out}")
    print(f"  분량: {len(text):,}자")
    print(f"  토큰: 입력 {usage.get('prompt_tokens','?')} / "
          f"출력 {usage.get('completion_tokens','?')}")
    print("\n--- 앞부분 미리보기 ---")
    print(text[:700])


if __name__ == "__main__":
    main()
