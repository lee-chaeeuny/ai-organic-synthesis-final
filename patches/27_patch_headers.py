# -*- coding: utf-8 -*-
"""마지막 패치. 겉모양 세 가지를 고친다.

  1) 표 머리글이 CSV 열 이름(route_id, yieldbert_raw_percent ...) 그대로 나온다
  2) 자료 파일 이름(route_alternatives.csv 등)이 본문 문장에 나온다
  3) JSON 필드명(derived.applicability, count, ids, total)이 본문에 나온다

SKILL.md 에 규칙을 넣고, audit.py 에 검사 두 개를 더한다.
"""
import re
from pathlib import Path

SK = Path("skill/synthesis-report/SKILL.md")
AU = Path("skill/synthesis-report/scripts/audit.py")

SECTION = """

# 표 머리글과 문장 표기

**표의 머리글은 한국어로 바꿔 쓴다.** 자료 파일의 열 이름을 그대로 쓰지 않는다.
아래 대응표를 쓰고, 여기 없는 열은 뜻이 통하는 짧은 한국어로 옮긴다.

| 열 이름 | 표 머리글 | 열 이름 | 표 머리글 |
|---|---|---|---|
| `route_id` `route_index` `routes` | 경로 번호 | `yieldbert_raw_percent` | Yield-BERT 원시(%) |
| `n_steps` `forward_step` | 단계 | `drfp_raw_percent` | DRFP 원시(%) |
| `n_precursors` | 전구체 수 | `drfp_tree_std_pp` | DRFP 나무 간 표준편차(%p) |
| `n_in_stock` | 재고 보유 수 | `yieldbert_applicable` | Yield-BERT 적용 |
| `precursors` | 전구체 | `drfp_applicable` | DRFP 적용 |
| `score` | 점수 | `reported_yield_percent` | 보고 수율 |
| `id` | 반응 ID | `yieldbert_reason` `drfp_reason` | 적용 판정 사유 |
| `reaction_class_ko` | 반응 유형 | `reactants` | 반응물 |
| `policy_probability` | 정책 확률 | `product` | 생성물 |
| `rank` | 순위 | `product_formula` | 분자식 |
| `parrot_components` | Parrot 성분 | `atoms_lost` | 빠진 원자 |
| `parrot_score` | Parrot 점수 | `reactant_stock` | 반응물 재고 |
| `askcos_solvent` | ASKCOS 용매 | `verdict` | 판정 |
| `askcos_reagent` | ASKCOS 시약 | `critic_notes` | Critic 의견 |
| `askcos_catalyst` | ASKCOS 촉매 | `model` | 모델 |
| `askcos_temperature_c` | ASKCOS 온도(℃) | `check` | 항목 |
| `askcos_score` | ASKCOS 점수 | `value` | 값 |
| `shared` | 공통 성분 | | |

적용 칸의 `True` `False` 는 **적용 / 적용 불가** 로 쓴다. 참·거짓이라고 쓰지 않는다.

**자료 파일 이름과 필드명을 본문 문장에 쓰지 않는다.** 보고서를 읽는 사람은 그 파일을
보지 않는다. 아래처럼 바꾼다.

| 쓰지 않는다 | 이렇게 쓴다 |
|---|---|
| 탐색된 경로는 `route_alternatives.csv` 에 정리되어 있다 | 탐색된 경로는 표 1과 같다 |
| `bond_strategies.csv` 에 계산되어 있는 묶음을 그대로 소개한다 | (이 문장을 아예 쓰지 않고 바로 묶음을 설명한다) |
| `condition_agreements.csv` 에 계산되어 있는 합의 사례를 소개한다 | (바로 사례를 쓴다) |
| `summary.json` 의 `derived.applicability` 에 정리되어 있다. Yield-BERT 는 count 0, ids [], total 9 다 | Yield-BERT 는 9건 가운데 적용 가능한 반응이 없었고, DRFP 는 9건 가운데 rxn006 한 건이었다 |

자료가 어디서 왔는지는 표 번호로 가리킨다. 파일 이름은 스킬 안에만 둔다.
"""

md = SK.read_text(encoding="utf-8")
if "# 표 머리글과 문장 표기" in md:
    print("SKILL.md : 이미 있음")
else:
    SK.write_text(md.rstrip() + SECTION, encoding="utf-8")
    print("SKILL.md : 표 머리글·문장 표기 규칙 추가")

# --- audit.py 에 검사 두 개 ---
a = AU.read_text(encoding="utf-8")
ANCHOR = '    chk("정합성", "온도 섭씨 표기", "℃" in text or "°C" in text or "섭씨" in text)\n'
NEW = ANCHOR + '''
    cols = ["route_id", "n_steps", "n_precursors", "n_in_stock", "policy_probability",
            "reaction_class_ko", "yieldbert_raw_percent", "drfp_raw_percent",
            "drfp_tree_std_pp", "yieldbert_applicable", "drfp_applicable",
            "reported_yield_percent", "forward_step", "product_formula", "atoms_lost",
            "reactant_stock", "parrot_components", "askcos_temperature_c",
            "route_index", "critic_notes", "parrot_score", "askcos_score"]
    found = sorted({c for c in cols if c in text})
    chk("배점2 가독성", "표 머리글 한국어", not found,
        f"영어 열 이름 {len(found)}개: {', '.join(found[:4])}")

    files = sorted(set(re.findall(r"[A-Za-z_][\\w./-]*\\.(?:csv|json)", text)))
    chk("배점2 가독성", "본문에 자료 파일 이름 없음", not files,
        f"{len(files)}개: {', '.join(files[:4])}")
'''
if "표 머리글 한국어" in a:
    print("audit.py : 이미 있음")
elif ANCHOR not in a:
    print("[경고] audit.py 자리 못 찾음")
else:
    AU.write_text(a.replace(ANCHOR, NEW, 1), encoding="utf-8")
    print("audit.py : 검사 2개 추가 (표 머리글, 파일 이름)")
