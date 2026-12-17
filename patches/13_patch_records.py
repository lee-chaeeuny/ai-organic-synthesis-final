# -*- coding: utf-8 -*-
"""
기록 파일과 SKILL.md 를 고친다.

  1) results/imatinib/failures.md
     ASKCOS 항목이 '미실행' 상태로 남아 있어 summary.json 과 어긋난다.
     실행 환경을 바꿔 해결한 기록으로 다시 쓴다.
     'PP 보고서에 쓰지 않는다' 처럼 지시문으로 끝나는 문장을 서술문으로 바꾼다.
     보고서를 쓰는 모델이 이 문장을 그대로 옮겨 본문에 넣었기 때문이다.

  2) skill/synthesis-report/SKILL.md
     자료 파일에 들어 있는 지시문도 옮기면 안 된다는 규칙을 넣는다.

  원문은 각각 .bak 으로 남긴다.
"""
import os, sys, shutil

F = "results/imatinib/failures.md"
S = "skill/synthesis-report/SKILL.md"
for p in (F, S):
    if not os.path.exists(p):
        sys.exit(f"{p} 를 찾지 못했다. 저장소 최상위에서 실행할 것.")

# ------------------------------------------------------------------ failures
f = open(F, encoding="utf-8").read()

OLD_ASK = """## ASKCOS context_recommender — 미실행
- 중단 단계: 컨테이너 기동 후 추론 요청
- 증상: 컨테이너는 Up 이지만 서비스가 응답하지 않는다.
- 로그: `The TensorFlow library was compiled to use AVX instructions, but these aren't available on your machine.`
- 원인: Apple Silicon 에서 linux/amd64 이미지를 Rosetta 2 로 돌리는 환경은 AVX 명령어를 제공하지 않는다.
- 대체하지 않았다. 조건 예측은 Parrot 결과만 쓴다.
- 영향: 반응 온도를 예측하는 모델이 없다. Parrot 의 공개 USPTO 설정은 온도를 내지 않는다."""

NEW_ASK = """## ASKCOS context_recommender — 환경을 바꿔 실행

### 1차 시도 (Apple Silicon) — 실패
- 중단 단계: 컨테이너 기동 후 추론 요청
- 증상: 컨테이너는 Up 이지만 서비스가 응답하지 않았다.
- 로그: `The TensorFlow library was compiled to use AVX instructions, but these aren't available on your machine.`
- 원인: Apple Silicon 에서 linux/amd64 이미지를 돌리는 환경에서는 AVX 명령어를 쓸 수 없었다. Docker Desktop 의 Rosetta 2 와 OrbStack 의 자체 에뮬레이션에서 각각 `grep -c avx /proc/cpuinfo` 가 0 이었다.

### 2차 시도 (x86_64 리눅스) — 성공
- 환경: GitHub Codespaces. 같은 확인 명령에서 AVX 가 2 로 나왔다.
- 추가로 필요했던 것: 기본 Dockerfile 은 코드만 넣는다. `scripts/download_trained_models.sh` 로 학습된 가중치를 따로 내려받기 전에는 `app/resources/models/context/v1/model.json` 을 찾지 못해 요청이 HTTP 500 으로 떨어졌다.
- 결과: 반응 9건 전부에 대해 상위 3개 조건을 받았다. 원본은 `raw/askcos_raw.json`, 정리본은 `tables/askcos_top3.csv` 에 있다.
- 응답의 역할 이름표가 화학적 역할과 어긋났다. 9건 전부에서 용매가 `REAGENT` 칸에, 시약이 `SOLVENT` 칸에 나왔다. 화합물 정체를 기준으로 다시 분류한 값이 `tables/askcos_top3.csv` 의 `solvent`·`reagent`·`catalyst` 열이다."""

OLD_LINE = "- 폐기한 출력은 `data/yields/_DISCARDED_yields_predicted.csv` 로 옮겼고 보고서에 쓰지 않는다."
NEW_LINE = "- 폐기한 출력은 `data/yields/_DISCARDED_yields_predicted.csv` 로 옮겼다. 교정 전 값은 이후 어느 집계에도 반영하지 않았다."

for o in (OLD_ASK, OLD_LINE):
    if o not in f:
        sys.exit(f"failures.md 에서 찾을 문장이 없다:\n  {o.splitlines()[0][:70]}")

shutil.copy2(F, F + ".bak")
f = f.replace(OLD_ASK, NEW_ASK, 1).replace(OLD_LINE, NEW_LINE, 1)
open(F, "w", encoding="utf-8").write(f)
print("failures.md 수정 완료")

# ------------------------------------------------------------------ SKILL
s = open(S, encoding="utf-8").read()
ANCHOR = """- 보고서의 마지막 문장까지 **"~하지 않는다", "~해야 한다", "~로 쓴다"로 끝나는 문장이 없는지** 확인한다. 있으면 관찰이나 판단을 서술하는 문장으로 바꾼다."""
ADD = """- **자료 파일에 들어 있는 문장도 그대로 옮기지 않는다.** `failures.md`, `step_notes.md`, `target_selection.md` 는 작업 기록이어서 "~쓰지 않는다", "~확인한다" 같은 지시문이 섞여 있을 수 있다. 그 문장을 본문에 복사하면 보고서가 스스로에게 지시하는 글이 된다. 거기 적힌 **사실만** 가져와 서술문으로 바꾼다.
  - 나쁜 예: "폐기된 출력은 보고서에 쓰지 않는다."
  - 좋은 예: "교정 전 출력은 집계에서 제외하였다."
"""
if ANCHOR not in s:
    sys.exit("SKILL.md 에서 기준 문장을 찾지 못했다.")
if "자료 파일에 들어 있는 문장도" in s:
    print("SKILL.md 는 이미 수정되어 있다.")
else:
    shutil.copy2(S, S + ".bak")
    open(S, "w", encoding="utf-8").write(s.replace(ANCHOR, ADD + ANCHOR, 1))
    print("SKILL.md 수정 완료")

# ------------------------------------------------------------------ 확인
import re
IMP = re.compile(r"(하지 않는다|해야 한다|로 쓴다|반드시 표시한다|따로 적는다|확인한다"
                 r"|쓰지 않는다|적지 않는다|만들지 않는다|비교하지 않는다|넣지 않는다)\s*[.。]?\s*$")
print("\n기록 파일 안에 남은 지시문")
left = 0
for p in ("results/imatinib/failures.md", "results/imatinib/step_notes.md",
          "results/imatinib/target_selection.md"):
    if not os.path.exists(p): continue
    for i, line in enumerate(open(p, encoding="utf-8"), 1):
        for part in line.rstrip().split(". "):
            if IMP.search(part.strip()):
                print(f"  {p}:{i}  {part.strip()[:70]}")
                left += 1
print("  없음" if left == 0 else f"  {left}건 남음")
