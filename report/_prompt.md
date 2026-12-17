# 지침 (SKILL.md)

이 지침을 그대로 따른다.

---
name: synthesis-report
description: 물질 이름과 SMILES가 주어지면 합성 경로·반응 조건·산출율 예측 모델을 실행하고, 그 결과만 근거로 구조 이미지가 들어간 한국어 합성 보고서(20쪽 이하)를 작성한다. 약물의 합성 경로 예측, 조건·수율 모델 결과 정리, 합성 보고서 작성이 필요할 때 사용한다.
---

# 작성 모델과 호출 설정

최종 보고서를 쓰는 모델은 **Solar Pro 4**다. 다른 모델로 초안을 만들지 않는다.

| 항목 | 값 |
|---|---|
| 모델 | `solar-pro4` (응답 스냅샷 `solar-pro4-260806`) |
| 엔드포인트 | `https://api.upstage.ai/v1/chat/completions` |
| 컨텍스트 | 512K. 이 스킬의 입력은 2만 토큰 이하라 분할하지 않는다 |
| `reasoning_effort` | **`max`** |
| `max_tokens` | **64000**. 이 값은 추론과 본문을 합한 한도다. `reasoning_effort=max` 에서는 추론만으로 3만 토큰을 넘기기도 하므로, 32000 으로 두면 본문이 비어서 돌아온다 |
| `temperature` | 0.2 |

`reasoning_effort`를 지정하지 않으면 기본값으로 돌아가 같은 입력에서도 결과가 달라진다. 반드시 명시한다.

API 키는 환경변수 `UPSTAGE_API_KEY`에서만 읽는다. 이 파일, 저장소, 화면 캡처 어디에도 키를 적지 않는다.

# 입력

| 항목 | 필수 | 예 |
|---|---|---|
| 물질 이름 | 필수 | 이매티닙 (imatinib) |
| SMILES | 필수 | `CC1=C(C=C(C=C1)NC(=O)C1=CC=C(CN2CCN(C)CC2)C=C1)NC1=NC=CC(=N1)C1=CC=CN=C1` |
| 선택 이유 메모 | 선택 | 있으면 보고서 1절에 쓴다 |

SMILES를 RDKit으로 읽지 못하거나 이름과 구조가 맞지 않으면 **작업을 멈추고** 사용자에게 알린다.

# 작업 폴더

```
results/<영문 소문자 이름>/
  input.json         입력 (name, name_ko, smiles)
  names.json         화합물·반응 유형 이름. PubChem 조회 근거를 함께 담는다
  target_selection.md 물질 선정 근거
  step_notes.md      단계별 확인 기록. 코드로 확인한 내용만
  failures.md        실패·중단 기록
  raw/               모델 원본 출력. 만든 뒤에는 고치지 않는다
  summary.json, tables/   collect_results.py 가 만든다
report/
  report.md, report.docx, figures/
skill/synthesis-report/
  SKILL.md, scripts/
```

# 절차

단계마다 결과를 파일로 저장한다. 어느 단계든 실패하면 "실패했을 때"를 따른다.

1. **입력 점검** `input.json`을 만든다.
2. **경로 예측** AiZynthFinder를 실행해 `aizynth_route.json.gz`, `aizynth_routes_summary.csv`, `aizynth_reactions_forward.csv`를 저장한다. SynthEx도 실행해 `synthex_manifest.json`, `synthex_strategies.json`을 남긴다.
3. **경로 채택** `08_organize.py --route <번호>`. 이 스크립트는 단계 순서를 세우고, 모든 반응물이 재고 전구체이거나 앞 단계 생성물인지, 마지막 생성물이 목표물인지 검증한다. 검증에 실패하면 이어지는 경로 번호를 알려주고 멈춘다. 같은 실행에서 `step_notes.md`(조성 수지 포함), `model_versions.json`, `failures.md`를 만든다.
4. **이름 확인** `07_names.py`. 구조로 PubChem을 조회해 CID와 IUPAC 이름을 `names.json`에 남긴다. **이름을 새로 지어내지 않는다.** 한글 이름이 없는 화합물은 SMILES 그대로 쓴다.
5. **반응 조건** Parrot을 실행해 `parrot_raw.csv`를 저장하고, 화합물명으로 옮긴 `parrot_top3_named.csv`를 만든다. ASKCOS를 실행했으면 `askcos_raw.json`도 저장한다.
6. **산출율** `05_yields_v3.py`(Yield-BERT)와 `06_drfp_rf.py`(DRFP + 랜덤 포레스트)를 실행한다. 두 스크립트는 아래 "산출율 적용 판정"을 함께 기록한다.
7. **취합** `python skill/synthesis-report/scripts/collect_results.py --dir results/<이름>`. `names_missing`에 나온 화합물은 `names.json`에 이름을 추가한다.
8. **그림** `make_figures.py`, `draw_routes_hq.py`로 `report/figures/`를 채운다.
9. **보고서 작성** 아래 "보고서 구성"과 "문체와 근거"를 따라 `report/report.md`를 쓴다.
10. **검산과 변환** `python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/<이름>`와 `python skill/synthesis-report/scripts/check_text.py --report report/report.md --dir results/<이름>` 이 **둘 다 지적 0개**가 될 때까지 고친다. 고치는 대상은 보고서가 아니라 이 지침이다. 통과한 뒤 `md_to_docx.py`로 변환한다.

# 사용하는 모델

| 역할 | 모델 | 저장소 |
|---|---|---|
| 합성 경로 | AiZynthFinder | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex/tree/submission |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 산출율(수율) | Yield-BERT (rxn_yields) | https://github.com/rxn4chemistry/rxn_yields |
| 산출율(수율) | DRFP | https://github.com/reymond-group/drfp |

보고서 7절 표에는 **여섯 모델을 모두** 쓰고, 실행하지 않은 모델은 "실행하지 않음"과 이유를 적는다.

# 모델별 입력·실행·출력·해석 주의

## AiZynthFinder
- **입력** 목표 SMILES와 `config.yml` (확장 정책 `uspto`, 재고 `zinc`)
- **실행** `AiZynthFinder(configfile=...)` → `expansion_policy.select("uspto")` → `stock.select("zinc")` → `tree_search()` → `build_routes()` → `extract_statistics()`
- **출력** 탐색 통계, 경로 트리, 정방향 반응 목록
- **해석 주의** `policy_probability`는 템플릿을 먼저 볼 우선순위이며 수율도 성공 확률도 아니다. 재고에 있다는 기록은 실시간 구매 가능을 뜻하지 않는다. 반응이 경로별로 중복 제거되어 저장되므로, 한 경로의 단계를 `route_id`만으로 모으면 공유 단계가 빠질 수 있다. 3번 절차의 검증을 반드시 통과시킨다.

## SynthEx
- **입력** 목표 SMILES. 새 물질에는 외부 LLM 호출이 필요해 키와 한도가 든다.
- **출력** `synthex_summary.json`과 `tables/synthex_routes.csv`에 전략 문자열, 경로별 단계 수, Critic 판정(`is_satisfactory`, `balance_check`, `status`), 검토 의견이 들어 있다. 보고서 4절에서 전략과 경로를 그대로 소개하고, 판정이 갈린 경로는 판정 값을 함께 쓴다.
- **해석 주의** 자동 실행이 끝까지 가지 않을 수 있다. 완료한 단계와 중단 지점을 `failures.md`와 보고서 6절에 쓴다. 템플릿 기반 탐색이 재고 물질로 보고 멈춘 중간체를 SynthEx가 한 단계 더 분해하는 경우가 있다. 두 모델의 결과가 다르면 어느 쪽이 맞다고 쓰지 말고 차이를 그대로 적는다.

## ASKCOS context_recommender
- **입력** JSON `{"smiles": "<반응 SMILES>", "reagents": [], "n_conditions": 3}`
- **실행** CPU Docker 이미지를 띄우고 `POST http://localhost:9901/api/v2/condition/FP`
- **출력** 후보마다 `agents`, `temperature`(K), `score`
- **해석 주의** 온도는 켈빈이다(°C = K − 273.15). `amt`는 단위가 정의되지 않아 쓰지 않는다. `score`는 시약 점수의 곱이며 수율이 아니다. Apple Silicon에서 Rosetta 2로 돌리면 AVX 명령어가 없어 TensorFlow 추론이 기동하지 않는다. 그 경우 실행하지 않았다고 쓰고, **반응 온도를 내는 모델이 없다는 사실**을 6절과 8절에 함께 적는다.

## Parrot
- **입력** 반응 SMILES를 한 줄씩 적은 텍스트 파일
- **실행** `python inference.py --config_path configs/config_inference_use_uspto.yaml --input_path <입력.txt> --output_path <출력.csv> --num_workers 1 --inference_batch_size 1 --gpu -1`
- **출력** CSV (`rxn_smiles, top-k, catalyst1, solvent1, solvent2, reagent1, reagent2, scores`)
- **해석 주의** 공개 USPTO 설정은 **온도를 예측하지 않는다**. 빈 칸은 빈 슬롯이다. 성분은 칸 이름 그대로 역할(촉매, 용매, 시약)로 쓴다. `scores`는 빔 서치 순위 점수이며 수율도 확률도 아니다. 필수 촉매를 빠뜨릴 수 있다(예: Buchwald-Hartwig 후보에 Pd 공급원이 없음). 같은 후보 안의 성분이 서로 반응하는지 확인한다 — `collect_results.py`가 `review_flags`로 표시한다.

## Yield-BERT (rxn_yields)
- **입력** 조건 성분을 포함한 반응 SMILES (반응물 + Pd + 리간드 + 염기 + 첨가제 >> 생성물)
- **실행** `rxn_yields.core.SmilesClassificationModel`로 `trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10`을 불러 CPU 추론한다.
- **해석 주의** **일반 `ClassificationModel`을 쓰면 안 된다.** SMILES 전용 토크나이저가 아니면 입력이 잘못 분절되어 결과가 무의미해진다. 출력은 표준화된 값이므로 **학습 분할의 평균·표준편차로 역변환**한다(`× std + mean`). ×100이 아니다. 두 설정 중 하나라도 틀리면 숫자는 나오지만 학습 범위 안 대조군에서 오차가 급격히 커지므로, 대조군 검증을 반드시 함께 보고한다.

## DRFP + 랜덤 포레스트
- **입력** 조건 성분을 포함한 반응 SMILES (반응물·용매·염기 >> 생성물)
- **실행** 저장소의 `data/az/az-2048-3-true.pkl.gz`에서 train+valid(577건)로 `RandomForestRegressor(n_estimators=1000)`를 학습하고 test(225건)로 성능을 잰다. 경로 반응은 `DrfpEncoder.encode(..., n_folded_length=2048, radius=3, rings=True)`로 지문을 만든다.
- **해석 주의** **DRFP 자체는 지문이며 수율은 회귀 모델이 낸다.** 지문만 만들고 수율을 말하면 안 된다. 나무 간 예측 표준편차를 함께 보고한다. AstraZeneca 실험노트 자료는 고속 실험 자료보다 반응 공간이 넓어 성능이 크게 낮게 나온다. 낮은 R²를 모델 결함으로 쓰지 말고 자료 성격의 차이로 적는다.

# 산출율 적용 판정

단계마다 두 모델에 대해 다음을 확인하고 `applicable_as_yield_prediction`과 이유를 기록한다.

1. 반응 유형이 모델의 학습 범위 안에 있는가
2. 입력 구성이 학습 입력과 같은가 (조건 성분 포함 여부)
3. 학습 입력에 있는 성분이 빠지지 않았는가 (Yield-BERT는 Pd 공급원을 요구하고, DRFP는 용매·염기를 요구한다)

학습 범위 밖 반응에서 예측값이 어떻게 움직이는지는 추측하지 말고 `all_reactions.csv`의 9건을 직접 보고 쓴다. 값이 좁은 구간에 몰려 있으면 그 구간을 숫자로 적고, 대조군이 실측을 따라간 범위와 비교한다.

적용 판정 결과를 쓸 때는 **전체 반응 9건 기준인지, 채택 경로의 단계 기준인지 매번 밝힌다.** 범위를 밝히지 않으면 "적용 가능한 반응이 없다"와 "한 건 있다"가 같은 절에서 충돌한다. 두 집합의 숫자가 서로 어긋나지 않는지 확인한다.

반응 유형이 학습 범위 안인지와, 입력 구성이 맞는지는 **서로 다른 조건이다.** 유형은 맞는데 성분이 빠져서 적용 불가인 경우를 "학습 범위 밖"이라고 쓰지 않는다. 그 경우에는 "유형은 학습 범위 안이지만 Pd 공급원이 빠져 적용하지 못했다"처럼 사유를 구분해 쓴다.

판정은 **모델별로 따로** 한다. 한 모델이라도 세 조건을 모두 통과하면 **그 모델의 값이 그 반응의 보고 수율**이다. 두 모델이 모두 통과해야 하는 것이 아니다. 통과한 모델이 둘이면 Yield-BERT 값을 쓴다.

**셋 다 "예"일 때만** 그 값을 수율로 보고한다. 적용 가능한 반응이 한 건이라도 있으면, 채택 경로 밖의 반응이라도 **6절 본문에 그 반응과 값을 따로 적는다.** 표 안에만 두고 넘어가지 않는다. 적용 가능한 반응이 하나도 없으면 그 사실을 한 문장으로 쓴다. 하나라도 "아니오"이면 원시 수치는 표에 진단값으로만 두고, 보고 수율은 "예측하지 못함"으로 쓴다. 적용 가능한 경우에도 나무 간 표준편차가 예측값에 맞먹으면 그 사실을 함께 쓴다.

단계 수율을 곱한 전체 수율이나 수율에 따른 경로 순위를 **만들지 않는다**.

# 검산 규칙

보고서를 저장하기 전에 아래를 모두 통과해야 한다. 하나라도 어긋나면 보고서를 저장하지 말고 어긋난 항목과 파일명을 반환한다.

1. `check_numbers.py`가 "근거를 찾지 못한 수치 0개"를 보고한다.
2. `tables/yields.csv`에서 `reported_yield_percent`가 비어 있지 않은 행의 수와, 보고서 4절에서 수율로 제시한 반응의 수가 같다.
3. `tables/route_steps.csv`의 행 수와 보고서 2절 표의 단계 수가 같다.
4. `summary.json`의 `models`에 있는 6개 모델이 모두 보고서 7절 표에 있다.
5. `summary.json`의 `names_missing`이 비어 있지 않으면, 그 화합물은 보고서에서 SMILES로만 쓴다.
6. `summary.json`의 `condition_conflicts`에 있는 항목이 모두 보고서 3절에 표시되어 있다.
7. 보고서에 쓴 반응 유형이 `tables/all_reactions.csv`의 `reaction_class_ko`와 같다.
8. 보고서가 다루는 물질이 `input.json`의 물질 하나뿐이다. 다른 물질을 분석 대상이나 대조군으로 쓰지 않았다.
9. 보고서에 `# 완료 점검` 절이 없다.
10. 보고서에 나오는 화합물 이름이 모두 `names.json` 또는 원본 기록(`synthex_summary.json` 등)에 있는 표기와 같다. 줄이거나 바꾼 이름이 없다.
11. "학습에 쓰지 않은"과 "학습 범위 밖"을 섞어 쓴 문장이 없다.
12. "~하지 않는다", "~해야 한다"로 끝나는 지시문이 본문과 표 칸에 없다.
13. 보고서 첫 줄이 물질 이름이 들어간 제목이다.
14. 8절이 일곱 소제목으로 나뉘어 있다.
15. `tables/all_reactions.csv`에서 적용 가능이 True 인 반응이 있으면, 그 반응과 값이 6절 본문에 있다.
16. 적용 판정을 언급한 모든 문장이 서로 어긋나지 않는다. 특히 "적용 가능한 반응이 없다"와 "한 건 있다"가 함께 있지 않다.
17. 반응 유형이 학습 범위 안인 반응(Buchwald-Hartwig)을 "학습 범위 밖"이라고 쓴 문장이 없다.
18. 그림 번호를 본문에서 언급했다면 실제로 넣은 그림 수와 맞는다.
19. 문헌·특허·실험 보고를 언급한 문장이 없다. 자료 밖 지식으로 경로나 조건을 정당화한 문장이 없다.
20. 화합물 이름의 철자가 `names.json` 과 글자 단위로 같다.
21. `check_text.py` 가 지적 0개를 보고한다. (URL 철자, 단위, 지침 문장, 자료 밖 근거를 기계로 확인한다)

# 중단 조건

아래에 해당하면 보고서를 생성하지 말고 멈춘 지점과 파일명을 반환한다.

- `results/<이름>/summary.json` 또는 `tables/`가 없다
- `raw/route_reactions.json`의 마지막 단계 생성물이 `input.json`의 SMILES와 다르다
- `yieldbert_route_results.json`에 `held_out_in_domain_controls`가 없다 (모델이 작동하는지 확인하지 않은 상태다)
- Yield-BERT 대조군의 MAE가 15 %p를 넘는다 (모델을 잘못 불러온 신호다)
- 보고서가 20쪽을 넘는다

# 보고서 구성

필수 내용은 **선택한 물질과 이유**, **경로·조건·산출율 결과**, **모델의 성능과 한계(예측 실패 사례 포함)**다. 20쪽 이하, 본문 11pt. 표와 그림을 먼저 두고 문장은 해석만 쓴다.

| 절 | 내용 | 표·그림 |
|---|---|---|
| 1. 서론 | 무엇을 어떤 모델로 했는지 세 문장 이내 | 그림: 목표 구조 |
| 2. 대상 물질 선정 | `target_selection.md`와 구조에 근거한 선정 이유 | |
| 3. 방법 | 모델 여섯과 실행 여부, 입력·출력 형식 | |
| 4. 합성 경로 예측 결과 | 탐색 통계 / 고유 반응 전체 / 같은 결합에 대한 서로 다른 활성화 전략 / 개별 반응식 / **SynthEx 전략과 경로, 두 모델의 접근 차이** | 그림: 경로 트리·반응식, 표: `route_steps.csv` `route_alternatives.csv` `all_reactions.csv` |
| 5. 합성 조건 예측 결과 | 반응마다 상위 3개 후보와 화학적 검토. `review_flags`에 걸린 후보는 반드시 표시 | 표: `all_conditions_top3.csv` |
| 6. 산출율 예측 결과 | 두 모델의 원시 출력, 적용 판정과 이유, 보고 수율, 대조군 검증. **전체 9건의 원시 출력(`all_reactions.csv`)이 어느 범위에 분포하는지 실제 값으로 쓴다** | 표: `yields.csv` `model_checks.csv` |
| 7. 종합 및 고찰 | 채택 경로의 단계별 조건과 수율을 모아 정리하고 채택 기준을 쓴다 | 표 |
| 8. AI 모델의 성능 및 한계점 | 아래 일곱 가지를 **각각 소제목으로 나누어** 쓴다. 표 한 개로 묶지 않는다 | 표 |
| 9. 참고 | 모델 저장소와 버전 | 표 |

보고서 첫 줄은 `# 이매티닙(Imatinib) 합성 경로·조건·산출율 예측 보고서` 처럼 **물질 이름이 들어간 제목**이다. 절은 그 아래 `## 1. 서론` 부터 시작한다.

8절은 아래 일곱 소제목으로 나눈다. 각 소제목 아래에 **이 프로젝트에서 실제로 관찰한 내용**을 두세 문장씩 쓴다. 표 한 개로 묶어 한 줄씩 적지 않는다.

1. 재현성 — 같은 입력으로 다시 돌렸을 때 무엇이 같았고 무엇이 달라질 수 있는지
2. 재고 의존성 — 재고 목록이 탐색 결과를 어떻게 제한했는지
3. 적용 범위 이탈 — 9건의 원시 출력이 어느 구간에 몰렸는지, 대조군과 어떻게 달랐는지
4. 모델 간 불일치 — 두 경로 모델이 무엇을 다르게 냈는지
5. 조건 예측의 한계 — 온도가 없는 점, 필수 촉매 누락, 성분끼리 반응하는 후보
6. 미수행 모델 — 어디까지 갔고 왜 멈췄는지
7. 점수의 해석 — 각 점수가 무엇이고 무엇이 아닌지

절 번호는 1에서 9까지 한 자리 정수만 쓴다. **하위 제목에는 번호를 붙이지 않는다** (`### 탐색 통계`로 쓰고 `### 4.1 탐색 통계`로 쓰지 않는다). 소수점 번호는 검산기가 수치로 읽어 근거 없는 값으로 잡는다.

경로 번호는 `route_alternatives.csv`의 `route_id` 값 그대로 쓴다. `경로 1`로 쓰고 `route 01`처럼 자릿수를 채우지 않는다.

**`# 완료 점검` 절을 보고서에 넣지 않는다.** 완료 점검은 보고서 파일 밖, 최종 답변에만 쓴다. 보고서 마지막 절은 9절이다.

**검산 결과를 보고서에 쓰지 않는다.** 검산은 보고서를 저장한 뒤에 돌리므로, 보고서를 쓰는 시점에는 그 수를 알 수 없다. 추정하거나 "통과 가정"이라고 쓰지 않는다.

추가 분석(하네스별 비교, MOPAC 계산, EPI Suite 물성, Discovery Studio 3차원 구조)을 했다면 8절에 쓴다. 그 수치는 `results/<이름>/extra/`에 저장해 `check_numbers.py`가 확인하게 한다. **하지 않은 분석은 쓰지 않는다.**

# 용어 구분

다음 두 가지를 섞어 쓰면 대조군 검증의 의미가 뒤집힌다. 반드시 구분해서 쓴다.

| 말 | 뜻 | 이 프로젝트에서 해당하는 것 |
|---|---|---|
| **학습에 쓰지 않은** (held-out) | 같은 자료에서 학습에 넣지 않고 남겨 둔 반응. 반응 유형은 학습 범위 **안**이다 | Yield-BERT 대조군 300건, DRFP 시험 225건 |
| **학습 범위 밖** (out-of-domain) | 모델이 배운 적 없는 종류의 반응 | 이매티닙 경로의 아미드 결합 형성, SNAr 반응 |

대조군에서 오차가 작았다는 사실은 **모델이 제대로 불러졌다는 증거**일 뿐, 학습 범위 밖 반응에도 맞는다는 뜻이 아니다. 두 문장을 한 절에 쓸 때 서로 어긋나지 않는지 확인한다.

# 문체와 근거

- 한국어 평서문(~다). 한 문단은 **세 문장 이하**.
- 수치, SMILES, 화합물 이름은 `summary.json`, `tables/`, `names.json`에서만 가져온다. 값이 없으면 "예측하지 못했다"고 쓴다.
- **자료에 없는 근거를 끌어오지 않는다.** 문헌, 특허, 실험 보고, 산업 공정에 대한 언급은 `results/` 안에 그 출처가 있을 때만 쓴다. "문헌에 보고된", "알려져 있다", "일반적으로 쓰인다" 같은 표현으로 자료 밖 지식을 보태지 않는다. 경로나 조건이 타당해 보이는 이유를 쓸 때도 `step_notes.md`와 표에 있는 사실만 근거로 든다.
- **화합물 이름을 줄이거나 바꾸지 않는다.** 자료에 영문 이름만 있으면 그 영문을 그대로 쓰거나 한 글자도 빼지 않고 옮긴다. 비슷해 보이는 짧은 이름으로 대체하면 다른 물질이 된다. 예를 들어 자료의 `pyridin-3-ylboronic acid`를 "피롤"로 줄여 쓰면 안 된다. 옮긴 이름이 확실하지 않으면 영문 원문을 괄호로 함께 적는다.
- SynthEx 의 Critic 검토 의견에 나오는 화합물과 반응 이름은 그 기록의 표현을 그대로 옮긴다.
- **저장소 주소는 `model_versions.json` 에서 글자 단위로 그대로 옮긴다.** 한 글자만 달라도 열리지 않는 주소가 된다. 외워서 쓰지 않는다.
- **단위를 구분한다.** 수율과 예측값은 `%`, 오차·표준편차·MAE 는 `%p` 다. 수율 값에 `%p` 를 붙이지 않는다.
- **생성 횟수, 실행 횟수처럼 자료에 없는 사실을 쓰지 않는다.**
- 화학 설명은 `step_notes.md`에 있는 내용만 쓴다. 명칭, 원자 번호, 결합 차수를 새로 설명하지 않는다.
- 모델 점수(정책 확률, Parrot 점수)는 수율이 아님을 처음 한 번만 쓰고, 서로 다른 모델의 점수를 비교하지 않는다.
- 한계는 **어떤 값이 어떤 조건에서 맞지 않았는지**로 한 번만 쓴다. "참고용입니다", "정확하지 않을 수 있습니다" 같은 면책 문구를 쓰지 않는다.
- **작업 과정을 쓰지 않는다.** "요청에 따라", "스크립트를 실행하여", 파일 경로, 파일 이름은 본문에 넣지 않는다.
- 표에 있는 수치를 문장으로 다시 나열하지 않는다. 표가 말하지 않는 판단만 쓴다.
- 한 개념에는 한 이름. 산출율은 처음에 "산출율(수율)"로 쓰고 이후 "수율"로 쓴다.
- 쓰지 않는 표현: "~라고 할 수 있다", "~인 것으로 사료된다", "매우", "다양한", "효과적으로", "성공적으로", "~에 대한 연구가 활발히 진행되고 있다".
- 실행하지 않은 모델을 실행한 것처럼 쓰지 않는다.
- **이 지침의 문장을 보고서에 옮기지 않는다.** 이 파일은 보고서를 쓰는 쪽에게 주는 지시이고, 보고서는 결과를 읽는 사람에게 주는 글이다. "~해야 한다", "~하지 않는다", "반드시 표시한다", "어느 쪽이 맞다고 쓰지 말고" 같은 지시문이 본문에 들어가면 안 된다. 지침이 요구한 내용은 **결과를 서술하는 문장으로 바꿔서** 쓴다.
  - 나쁜 예: "두 모델의 결과가 다르면 어느 쪽이 맞다고 쓰지 않는다."
  - 좋은 예: "두 모델은 서로 다른 경로 수를 냈다. 어느 쪽이 실험적으로 맞는지는 이 결과만으로 판단할 수 없다."
- 이 지침의 절차 번호(3번 절차 등), 스크립트 이름, 열 이름(`review_flags` 등)을 본문에 쓰지 않는다. 내용을 우리말로 풀어 쓴다.
  - 나쁜 예: "3번 절차의 검증을 통해 확인하였다." / "검토 플래그는 아래 표에 표시하였다." / "검토 플래그가 표시된 후보는 반드시 표시한다."
  - 좋은 예: "모든 반응물이 재고 전구체이거나 앞 단계 생성물인지 확인하였다." / "아래 조합은 성분끼리 반응한다."
- **표 칸 안도 본문과 같은 규칙을 따른다.** 표에 지침 문장을 옮겨 적지 않는다.
  - 나쁜 예: `| 재현성 | 같은 입력으로 다시 작성해도 결론이 같아야 한다. |`
  - 좋은 예: `| 재현성 | AiZynthFinder 의 경로 집합과 적용 판정은 같은 입력에서 같았다. |`
- 보고서의 마지막 문장까지 **"~하지 않는다", "~해야 한다", "~로 쓴다"로 끝나는 문장이 없는지** 확인한다. 있으면 관찰이나 판단을 서술하는 문장으로 바꾼다.
  - 나쁜 예: "서로 다른 모델의 점수를 비교하지 않는다."
  - 좋은 예: "세 모델의 점수는 정의가 서로 달라 같은 축에 두고 비교할 수 없다."
- "참고용", "주의가 필요하다" 같은 맺음말을 쓰지 않는다. 무엇이 왜 문제인지 한 번 쓰고 끝낸다.
- **표에 이미 있는 수치를 문장으로 다시 쓰지 않는다.** 표를 가리키고, 표가 말하지 않는 판단만 문장으로 쓴다. 예를 들어 표에 MAE와 R²가 있으면 문장에서는 "학습 범위 안에서는 오차가 작았고 범위 밖에서는 예측이 평균 부근에 몰렸다"처럼 해석만 쓴다.
- 선정 근거 파일에 후보로 적힌 물질이라도 `results/`에 그 물질의 모델 출력이 없으면 **분석 대상으로 쓰지 않는다.** 검토만 하고 넘긴 물질은 아예 언급하지 않거나, 분석하지 않았다고 한 문장으로 적는다. 대조군을 두지 않았으면 대조군이 있는 것처럼 쓰지 않는다.

# 실패했을 때

한 단계가 실패하면 중단한 단계와 오류 메시지를 `results/<이름>/failures.md`에 쓰고, 보고서 6절에 같은 내용을 쓴다. **대체 값을 만들지 않는다.** 모델이 숫자를 냈더라도 적용 판정이 "아니오"이면 실패 사례로 6절 표에 넣는다.

# 완료 점검

최종 답변에 다음을 쓴다.

- 필수 내용 세 가지(물질 선택 이유, 경로·조건·산출율 결과, 모델 성능과 한계)가 각각 몇 절에 있는지
- 실행하지 않은 모델과 이유
- `check_numbers.py` 결과 (확인한 수치 수, 근거를 찾지 못한 수치 수)
- 20쪽 이하인지
- 사용한 `reasoning_effort` 값

# 재현과 개선

같은 입력으로 다시 작성해도 채택 경로, 조건 후보, 적용 판정, 결론이 같아야 한다.

문체가 어색하거나 결과가 달라지면 **`report.md`를 직접 고치지 않는다.** 이 파일의 규칙(문체와 근거, 보고서 구성, 판정 규칙, 호출 설정)을 고쳐서 다시 생성한다.


---

# 자료
## summary.json (발췌)

```json
{
  "target": {
    "name": "imatinib",
    "name_ko": "이매티닙",
    "smiles": "CC1=C(C=C(C=C1)NC(=O)C1=CC=C(CN2CCN(C)CC2)C=C1)NC1=NC=CC(=N1)C1=CC=CN=C1"
  },
  "route_adopted_steps": 2,
  "route_search": {
    "routes_in_summary": 8,
    "top_score": 0.9940398539,
    "model": {
      "role": "합성 경로",
      "repository": "https://github.com/MolecularAI/aizynthfinder",
      "version": "4.4.1",
      "policy": "uspto",
      "stock": "zinc",
      "executed": true
    }
  },
  "all_reactions_count": 9,
  "route_alternatives_count": 8,
  "condition_conflicts": [
    {
      "id": "rxn004",
      "rank": 3,
      "flag": "3-클로로과벤조산 (mCPBA) + 수산화나트륨: 과산이 염기와 반응해 산화제로 쓰이지 못한다"
    }
  ],
  "askcos": "환경 제약으로 실행하지 않았다. 반응 온도를 내는 모델이 없다.",
  "temperature_predicted": false,
  "yield_checks": {
    "yieldbert": {
      "model": "Yield-BERT (rxn_yields)",
      "checkpoint": "rxn_yields/trained_models/buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10",
      "training_reaction_class": "Buchwald-Hartwig C-N coupling (Dreher & Doyle)",
      "held_out_n": 300,
      "held_out_mae_pp": 4.14,
      "held_out_r2": 0.9497,
      "mean_baseline_mae_pp": 24.75,
      "in_domain_controls": [
        {
          "row_index": 2906,
          "true_yield_percent": 0.0,
          "predicted_yield_percent": 0.73,
          "absolute_error_percentage_points": 0.73
        },
        {
          "row_index": 3384,
          "true_yield_percent": 1.01,
          "predicted_yield_percent": 2.12,
          "absolute_error_percentage_points": 1.11
        },
        {
          "row_index": 3369,
          "true_yield_percent": 4.11,
          "predicted_yield_percent": 3.68,
          "absolute_error_percentage_points": 0.43
        },
        {
          "row_index": 3502,
          "true_yield_percent": 9.33,
          "predicted_yield_percent": 8.64,
          "absolute_error_percentage_points": 0.69
        },
        {
          "row_index": 3690,
          "true_yield_percent": 15.19,
          "predicted_yield_percent": 23.3,
          "absolute_error_percentage_points": 8.11
        },
        {
          "row_index": 2964,
          "true_yield_percent": 23.32,
          "predicted_yield_percent": 24.71,
          "absolute_error_percentage_points": 1.4
        },
        {
          "row_index": 3475,
          "true_yield_percent": 31.39,
          "predicted_yield_percent": 29.66,
          "absolute_error_percentage_points": 1.74
        },
        {
          "row_index": 2814,
          "true_yield_percent": 40.33,
          "predicted_yield_percent": 41.45,
          "absolute_error_percentage_points": 1.12
        },
        {
          "row_index": 2780,
          "true_yield_percent": 49.3,
          "predicted_yield_percent": 46.35,
          "absolute_error_percentage_points": 2.95
        },
        {
          "row_index": 3095,
          "true_yield_percent": 58.01,
          "predicted_yield_percent": 53.74,
          "absolute_error_percentage_points": 4.27
        },
        {
          "row_index": 3458,
          "true_yield_percent": 70.14,
          "predicted_yield_percent": 72.95,
          "absolute_error_percentage_points": 2.81
        },
        {
          "row_index": 3234,
          "true_yield_percent": 80.59,
          "predicted_yield_percent": 85.44,
          "absolute_error_percentage_points": 4.85
        }
      ],
      "rank_flips": []
    },
    "drfp_random_forest": {
      "dataset": "AstraZeneca ELN (drfp 저장소 data/az)",
      "train_plus_validation_samples": 577,
      "test_samples": 225,
      "fingerprint_bits": 2048,
      "random_forest_trees": 1000,
      "mae_pp": 20.82,
      "r2": 0.2348,
      "mean_baseline_mae_pp": 25.59
    }
  },
  "yield_per_step": {
    "rxn001": {
      "yieldbert_raw_percent": 47.43,
      "drfp_raw_percent": 27.44,
      "drfp_tree_std_pp": 29.72,
      "applicable": {
        "yieldbert": false,
        "drfp": false
      },
      "reasons": {
        "yieldbert": "적용 불가: 학습 반응군(Buchwald-Hartwig C-N 커플링) 밖 / Pd 공급원이 조건 예측에 없음",
        "drfp": "적용 불가: 학습 반응군(아릴 할라이드 + 아민 C-N 커플링) 밖"
      },
      "reported_yield_percent": null
    },
    "rxn000": {
      "yieldbert_raw_percent": 42.99,
      "drfp_raw_percent": 33.29,
      "drfp_tree_std_pp": 28.79,
      "applicable": {
        "yieldbert": false,
        "drfp": false
      },
      "reasons": {
        "yieldbert": "적용 불가: 학습 반응군(Buchwald-Hartwig C-N 커플링) 밖 / Pd 공급원이 조건 예측에 없음",
        "drfp": "적용 불가: 학습 반응군(아릴 할라이드 + 아민 C-N 커플링) 밖"
      },
      "reported_yield_percent": null
    }
  },
  "ranking_permitted": false,
  "synthex": {
    "executed": true,
    "model": "gemini-3.7-flash",
    "status": "failed",
    "current_stage": "analyses",
    "failure": {
      "stage": "analyses",
      "category": "ValueError",
      "message": "every item in stage 'analyses' failed; first failure was ClientError: 429 RESOURCE_EXHAUSTED. {'error': {'code': 429, 'message': 'You exceeded your current quota, please check your plan and billing details. For more information on this error, head to: https://aistudio.google.com/docs/rate-limits. To monitor your current usage, head to: https://aistudio.google.com/rate-limit. \\n* Quota exceeded for metric: generativelanguage.googleapis.com/generate_content_free_tier_requests, limit: 20, model: gemini-3.8-flash, description: Generate content requests per day limit exceeded on Free Tier. See https://aistudio.google.com/docs/rate-limits.\\nPlease retry in 13h42m1.721495413s.', 'status': 'RESOURCE_EXHAUSTED', 'details': [{'@type': 'type.googleapis.com/google.rpc.Help', 'links': [{'description': 'Learn more about Gemini API quotas', 'url': 'https://aistudio.google.com/docs/rate-limits'}]}, {'@type': 'type.googleapis.com/google.rpc.QuotaFailure', 'violations': [{'description': 'Generate content requests per day limit exceeded on Free Tier. See https://aistudio.google.com/docs/rate-limits.', 'quotaMetric': 'generativelanguage.googleapis.com/generate_content_free_tier_requests', 'quotaId': 'GenerateRequestsPerDayPerProjectPerModel-FreeTier', 'quotaDimensions': {'location': 'global', 'model': 'gemini-3.8-flash'}, 'quotaValue': '20'}]}, {'@type': 'type.googleapis.com/google.rpc.RetryInfo', 'retryDelay': '49321s'}]}}"
    }
  },
  "models": {
    "AiZynthFinder": {
      "role": "합성 경로",
      "repository": "https://github.com/MolecularAI/aizynthfinder",
      "version": "4.4.1",
      "policy": "uspto",
      "stock": "zinc",
      "executed": true
    },
    "SynthEx": {
      "role": "합성 경로",
      "repository": "https://github.com/schwallergroup/synthex/tree/submission",
      "version": "submission 브랜치",
      "llm": "Gemini",
      "executed": true,
      "note": "경로 3건 생성. analyses 단계는 LLM 호출 한도로 미완료."
    },
    "ASKCOS context_recommender": {
      "role": "합성 조건",
      "repository": "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
      "version": "1.0-cpu 이미지",
      "executed": false,
      "note": "이미지 빌드와 모델 내려받기까지 완료. Rosetta 2 에뮬레이션에서 AVX 명령어를 쓸 수 없어 TensorFlow 추론이 기동하지 않았다."
    },
    "Parrot": {
      "role": "합성 조건",
      "repository": "https://github.com/wangxr0526/Parrot",
      "config": "config_inference_use_uspto.yaml",
      "executed": true,
      "note": "공개 USPTO 설정은 온도를 예측하지 않는다."
    },
    "Yield-BERT (rxn_yields)": {
      "role": "산출율(수율)",
      "repository": "https://github.com/rxn4chemistry/rxn_yields",
      "checkpoint": "buchwald_hartwig/FullCV_01_split_2768/checkpoint-1730-epoch-10",
      "model_class": "rxn_yields.core.SmilesClassificationModel",
      "executed": true
    },
    "DRFP + RandomForest": {
      "role": "산출율(수율)",
      "repository": "https://github.com/reymond-group/drfp",
      "fingerprint": "2048 bit, radius 3, rings",
      "regressor": "sklearn RandomForestRegressor(1000)",
      "training_data": "AstraZeneca ELN (data/az)",
      "executed": true
    }
  },
  "environment": {
    "python": "3.11.18",
    "platform": "macOS-15.7.4-arm64-arm-64bit",
    "rdkit": "2026.09.2",
    "generated_at": "2026-12-17 15:17:12"
  },
  "names_missing": []
}
```
## tables/all_conditions_top3.csv

```csv
id,reaction_class_ko,rank,components,score,review_flags
rxn000,SNAr (염소 이탈기),1,"용매1: DMF, 시약1: DIPEA",-2.691,
rxn000,SNAr (염소 이탈기),2,"용매1: 1,4-다이옥산, 시약1: p-TsOH, 시약2: 물",-3.071,
rxn000,SNAr (염소 이탈기),3,"용매1: THF, 시약1: 수소화나트륨(NaH)",-3.628,
rxn001,아미드 결합 형성,1,"용매1: 톨루엔, 시약1: 트라이메틸알루미늄(AlMe3)",-0.868,
rxn001,아미드 결합 형성,2,용매1: 메탄올,-3.003,
rxn001,아미드 결합 형성,3,"용매1: 메탄올, 시약1: 소듐메톡사이드",-3.382,
rxn002,아미드 결합 형성,1,"용매1: DMF, 시약1: DIPEA, 시약2: HATU",-2.576,
rxn002,아미드 결합 형성,2,"용매1: DMF, 시약1: CDI",-2.799,
rxn002,아미드 결합 형성,3,"용매1: DMF, 시약1: 트라이에틸아민, 시약2: HATU",-3.533,
rxn003,SNAr (설폭사이드 이탈기),1,"용매1: 아이소프로판올, 시약1: p-TsOH, 시약2: 물",-2.098,
rxn003,SNAr (설폭사이드 이탈기),2,"용매1: 아이소프로판올, 시약1: TFA",-2.329,
rxn003,SNAr (설폭사이드 이탈기),3,용매1: 아이소프로판올,-2.514,
rxn004,싸이오에터 산화 (mCPBA),1,용매1: 다이클로로메탄,-1.202,
rxn004,싸이오에터 산화 (mCPBA),2,용매1: 클로로포름,-2.036,
rxn004,싸이오에터 산화 (mCPBA),3,"용매1: 다이클로로메탄, 시약1: 수산화나트륨",-2.477,3-클로로과벤조산 (mCPBA) + 수산화나트륨: 과산이 염기와 반응해 산화제로 쓰이지 못한다
rxn005,SNAr (설폰 이탈기),1,용매1: 아이소프로판올,-2.103,
rxn005,SNAr (설폰 이탈기),2,"용매1: 아이소프로판올, 시약1: p-TsOH, 시약2: 물",-2.212,
rxn005,SNAr (설폰 이탈기),3,"용매1: 아이소프로판올, 시약1: TFA",-2.862,
rxn006,Buchwald-Hartwig 아민화,1,"용매1: 1,4-다이옥산, 시약1: Xantphos, 시약2: 탄산세슘",-2.056,
rxn006,Buchwald-Hartwig 아민화,2,"용매1: 1,4-다이옥산, 시약1: 탄산세슘",-2.498,
rxn006,Buchwald-Hartwig 아민화,3,"용매1: 1,4-다이옥산, 시약1: 아세트산칼륨",-2.499,
rxn007,아미드 결합 형성,1,"용매1: 톨루엔, 시약1: 트라이메틸알루미늄(AlMe3)",-0.771,
rxn007,아미드 결합 형성,2,"용매1: 메탄올, 용매2: 톨루엔, 시약1: 트라이메틸알루미늄(AlMe3)",-2.289,
rxn007,아미드 결합 형성,3,"용매1: THF, 시약1: 아이소프로필마그네슘클로라이드",-3.211,
rxn008,아미드 결합 형성,1,"용매1: 염화티오닐(SOCl2), 시약1: 트라이에틸아민",-2.294,
rxn008,아미드 결합 형성,2,"용매1: DMF, 시약1: 트라이에틸아민, 시약2: HATU",-2.656,
rxn008,아미드 결합 형성,3,"용매1: DMF, 시약1: DIPEA, 시약2: HATU",-2.963,
```
## tables/all_reactions.csv

```csv
id,reaction_class_ko,reactants,product,policy_probability,routes,yieldbert_raw_percent,drfp_raw_percent,drfp_tree_std_pp,yieldbert_applicable,drfp_applicable
rxn000,SNAr (염소 이탈기),2-클로로-4-(피리딘-3-일)피리미딘 + N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,이매티닙,0.0006,0,42.99,33.29,28.79,False,False
rxn001,아미드 결합 형성,"4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트",N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,0.6082,0,47.43,27.44,29.72,False,False
rxn002,아미드 결합 형성,"4-메틸벤젠-1,3-다이아민 + 4-[(4-메틸피페라진-1-일)메틸]벤조산",N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,0.0996,1,39.39,28.95,31.63,False,False
rxn003,SNAr (설폭사이드 이탈기),2-(메틸설피닐)-4-(피리딘-3-일)피리미딘 + N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,이매티닙,0.0004,2,55.99,28.21,29.34,False,False
rxn004,싸이오에터 산화 (mCPBA),3-클로로과벤조산 (mCPBA) + 2-(메틸설파닐)-4-(피리딘-3-일)피리미딘,2-(메틸설피닐)-4-(피리딘-3-일)피리미딘,0.887,2,35.47,30.77,29.86,False,False
rxn005,SNAr (설폰 이탈기),2-(메틸설포닐)-4-(피리딘-3-일)피리미딘 + N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,이매티닙,0.0002,4,53.72,31.74,29.16,False,False
rxn006,Buchwald-Hartwig 아민화,4-(피리딘-3-일)피리미딘-2-아민 + N-(3-브로모-4-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,이매티닙,0.0001,6,31.63,31.26,27.56,False,True
rxn007,아미드 결합 형성,3-브로모-4-메틸아닐린 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트,N-(3-브로모-4-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,0.7952,6,53.0,26.92,30.1,False,False
rxn008,아미드 결합 형성,3-브로모-4-메틸아닐린 + 4-[(4-메틸피페라진-1-일)메틸]벤조산,N-(3-브로모-4-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,0.0779,7,41.52,31.2,32.2,False,False
```
## tables/conditions_top3.csv

```csv
forward_step,id,model,rank,components,score,review_flags
1,rxn001,Parrot,1,"용매1: 톨루엔, 시약1: 트라이메틸알루미늄(AlMe3)",-0.868,
1,rxn001,Parrot,2,용매1: 메탄올,-3.003,
1,rxn001,Parrot,3,"용매1: 메탄올, 시약1: 소듐메톡사이드",-3.382,
2,rxn000,Parrot,1,"용매1: DMF, 시약1: DIPEA",-2.691,
2,rxn000,Parrot,2,"용매1: 1,4-다이옥산, 시약1: p-TsOH, 시약2: 물",-3.071,
2,rxn000,Parrot,3,"용매1: THF, 시약1: 수소화나트륨(NaH)",-3.628,
```
## tables/model_checks.csv

```csv
model,check,value
Yield-BERT,학습 외 반응 수,300
Yield-BERT,MAE(%p),4.14
Yield-BERT,R²,0.9497
Yield-BERT,평균 예측 기준 MAE(%p),24.75
Yield-BERT,순위가 뒤바뀐 쌍,없음
Yield-BERT,대조 2906: 실측 / 예측 / 절대 오차(%p),0.00 / 0.73 / 0.73
Yield-BERT,대조 3384: 실측 / 예측 / 절대 오차(%p),1.01 / 2.12 / 1.11
Yield-BERT,대조 3369: 실측 / 예측 / 절대 오차(%p),4.11 / 3.68 / 0.43
Yield-BERT,대조 3502: 실측 / 예측 / 절대 오차(%p),9.33 / 8.64 / 0.69
Yield-BERT,대조 3690: 실측 / 예측 / 절대 오차(%p),15.19 / 23.30 / 8.11
Yield-BERT,대조 2964: 실측 / 예측 / 절대 오차(%p),23.32 / 24.71 / 1.40
Yield-BERT,대조 3475: 실측 / 예측 / 절대 오차(%p),31.39 / 29.66 / 1.74
Yield-BERT,대조 2814: 실측 / 예측 / 절대 오차(%p),40.33 / 41.45 / 1.12
Yield-BERT,대조 2780: 실측 / 예측 / 절대 오차(%p),49.30 / 46.35 / 2.95
Yield-BERT,대조 3095: 실측 / 예측 / 절대 오차(%p),58.01 / 53.74 / 4.27
Yield-BERT,대조 3458: 실측 / 예측 / 절대 오차(%p),70.14 / 72.95 / 2.81
Yield-BERT,대조 3234: 실측 / 예측 / 절대 오차(%p),80.59 / 85.44 / 4.85
DRFP + 랜덤 포레스트,학습·검증 반응 수,577
DRFP + 랜덤 포레스트,시험 반응 수,225
DRFP + 랜덤 포레스트,MAE(%p),20.82
DRFP + 랜덤 포레스트,R²,0.2348
DRFP + 랜덤 포레스트,평균 예측 기준 MAE(%p),25.59
```
## tables/route_alternatives.csv

```csv
route_id,n_steps,n_precursors,n_in_stock,score,precursors
0,2,3,3,0.994,"2-클로로-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트"
1,2,3,3,0.994,"2-클로로-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 4-[(4-메틸피페라진-1-일)메틸]벤조산"
2,3,4,4,0.994,"3-클로로과벤조산 (mCPBA) + 2-(메틸설파닐)-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트"
3,3,4,4,0.994,"3-클로로과벤조산 (mCPBA) + 2-(메틸설파닐)-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 4-[(4-메틸피페라진-1-일)메틸]벤조산"
4,2,3,3,0.994,"2-(메틸설포닐)-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트"
5,2,3,3,0.994,"2-(메틸설포닐)-4-(피리딘-3-일)피리미딘 + 4-메틸벤젠-1,3-다이아민 + 4-[(4-메틸피페라진-1-일)메틸]벤조산"
6,2,3,3,0.994,4-(피리딘-3-일)피리미딘-2-아민 + 3-브로모-4-메틸아닐린 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트
7,2,3,3,0.994,4-(피리딘-3-일)피리미딘-2-아민 + 3-브로모-4-메틸아닐린 + 4-[(4-메틸피페라진-1-일)메틸]벤조산
```
## tables/route_steps.csv

```csv
forward_step,id,reaction_class_ko,reactants,product,product_formula,atoms_lost,policy_probability,reactant_stock
1,rxn001,아미드 결합 형성,"4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트",N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,C20H26N4O,C1H4O1,0.6082,"4-메틸벤젠-1,3-다이아민: ZINC; 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트: ZINC"
2,rxn000,SNAr (염소 이탈기),2-클로로-4-(피리딘-3-일)피리미딘 + N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드,이매티닙,C29H31N7O,Cl1H1,0.0006,2-클로로-4-(피리딘-3-일)피리미딘: ZINC; N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드: 앞 단계 생성물
```
## tables/synthex_routes.csv

```csv
route_index,n_steps,reaction_smiles,verdict,critic_notes
1,1,,balance_check=Step S1: MISSING from precursors (present in product): none; SURPLUS in precursors (lost in the forward step): 1x Cl. The surplus Cl atom is chemically justified as the chloride leaving group eliminated during nucleophilic acyl substitution to form the amide bond. PASS.; is_satisfactory=True; status=ok,"Amide coupling of 4-((4-methylpiperazin-1-yl)methyl)benzoyl chloride with 4-methyl-N1-(4-(pyridin-3-yl)pyrimidin-2-yl)benzene-1,3-diamine"
2,3,,status=review_failed,"Cross-coupling of N-(5-amino-2-methylphenyl)-4-((4-methylpiperazin-1-yl)methyl)benzamide with 2-chloro-4-(pyridin-3-yl)pyrimidine / Amide coupling of 4-methylbenzene-1,3-diamine with 4-((4-methylpiperazin-1-yl)methyl)benzoyl chloride / Suzuki-Miyaura cross-coupling of 2,4-dichloropyrimidine with pyridin-3-ylboronic acid"
3,1,,status=review_failed,Buchwald-Hartwig amination between 2-chloro-4-(pyridin-3-yl)pyrimidine and N-(5-amino-2-methylphenyl)-4-((4-methylpiperazin-1-yl)methyl)benzamide to forge the central C-N bond
```
## tables/yields.csv

```csv
forward_step,id,yieldbert_raw_percent,drfp_raw_percent,drfp_tree_std_pp,yieldbert_applicable,drfp_applicable,reported_yield_percent,yieldbert_reason,drfp_reason
1,rxn001,47.43,27.44,29.72,False,False,,적용 불가: 학습 반응군(Buchwald-Hartwig C-N 커플링) 밖 / Pd 공급원이 조건 예측에 없음,적용 불가: 학습 반응군(아릴 할라이드 + 아민 C-N 커플링) 밖
2,rxn000,42.99,33.29,28.79,False,False,,적용 불가: 학습 반응군(Buchwald-Hartwig C-N 커플링) 밖 / Pd 공급원이 조건 예측에 없음,적용 불가: 학습 반응군(아릴 할라이드 + 아민 C-N 커플링) 밖
```
## target_selection.md (물질 선정 근거)

# 대상 물질 선정

## 선정 결과

| 역할 | 물질 | 분자식 | MW | 고리 | 입체중심 |
|---|---|---|---|---|---|
| 주 분석 대상 | Imatinib (이매티닙, 글리벡) | C29H31N7O | 493.6 | 5 | 0 |
| 대조군 | Oseltamivir (오셀타미비르, 타미플루) | C16H28N2O4 | 312.4 | 1 | 3 |

### SMILES

```
imatinib     CC1=C(C=C(C=C1)NC(=O)C1=CC=C(CN2CCN(C)CC2)C=C1)NC1=NC=CC(=N1)C1=CC=CN=C1
oseltamivir  CCOC(=O)C1=C[C@@H](OC(CC)CC)[C@H](NC(C)=O)[C@@H](N)C1
```

모든 SMILES 는 RDKit 으로 파싱 및 정규화를 검증하였다.

---

## 1. Imatinib 을 주 분석 대상으로 선정한 이유

### 1.1 약리학적 의의
Imatinib 은 BCR-ABL 티로신 키나아제를 선택적으로 저해하는 최초의 표적 항암제로,
만성골수성백혈병(CML)의 치료 패러다임을 세포독성 항암화학요법에서 표적 치료로 전환시킨 분자다.
합성 경로 예측의 대상으로서 실질적인 의약화학적 중요성을 갖는다.

### 1.2 반응 유형의 다양성
단일 분자 내에 서로 성격이 다른 세 가지 결합 형성 반응이 포함되어 있다.

- 아미드 결합 형성 (amide coupling)
- 방향족 아민화 (aryl amination, 아미노피리미딘–아닐린 결합)
- N-알킬화 (벤질–피페라진 결합)

반응 유형이 다양할수록 합성 조건 예측 모델이 반응별로 서로 다른 조건을 제시하게 되어,
모델 출력의 타당성을 비교·평가할 수 있는 근거가 늘어난다.

### 1.3 수율 예측 모델과의 정합성
수율 예측에 사용하는 모델(rxn_yields)은 Buchwald–Hartwig 아민화 반응의
고속 실험(HTE) 데이터셋으로 학습되었다.
Imatinib 합성 경로에 방향족 아민화 단계가 포함되므로,
수율 예측이 모델의 학습 도메인 내에서 수행된다.
이는 예측값의 신뢰 구간을 논의할 수 있게 해 준다는 점에서 중요하다.

### 1.4 예측 실패 위험의 통제
입체중심이 없고(0개), 제네릭 의약품으로서 합성 특허가 다수 공개되어 있어
USPTO 기반 반응 데이터에 유사 반응이 충분히 포함되어 있을 것으로 판단된다.
템플릿 기반 역합성 모델이 경로를 탐색하지 못해 결과가 공집합이 되는 위험이 낮다.

---

## 2. Oseltamivir 를 대조군으로 선정한 이유

### 2.1 목적
단일 물질만으로는 모델이 성공하는 조건만 관찰되므로,
모델의 적용 한계를 드러낼 수 있는 대조 사례를 함께 분석한다.

### 2.2 선정 근거
Oseltamivir 는 사이클로헥센 골격에 3개의 연속된 입체중심을 가지며,
공업적으로는 시킴산(shikimic acid) 또는 퀸산(quinic acid) 유래 경로로 제조된다.
이러한 입체화학적으로 조밀한 구조는 반응 템플릿 라이브러리에 유사 사례가 드물어,
템플릿 선택 방식의 역합성 모델이 전형적으로 취약성을 보이는 영역에 해당한다.

### 2.3 기대되는 분석
Imatinib 과 Oseltamivir 에 동일한 모델군을 적용하여
다음 항목에서의 차이를 비교한다.

- 탐색 성공 여부 (is_solved) 및 제안 경로 수
- 제안된 경로의 화학적 타당성 (특히 입체화학 보존 여부)
- 템플릿 기반 모델과 생성형(LLM 기반) 모델 간 출력 차이

이 비교는 "AI 모델의 성능 및 한계점" 항목의 근거 자료로 사용한다.

## step_notes.md (단계별 확인 기록)

# 단계별 확인 기록

구조 해석, 조성 수지, 반응 유형 분류만 적는다. 확인하지 못한 내용은 '미확인'으로 둔다.

## 1단계 — rxn001

- 반응 유형: 아미드 결합 형성
- 반응물: 4-메틸벤젠-1,3-다이아민 + 메틸 4-[(4-메틸피페라진-1-일)메틸]벤조에이트
- 생성물: N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드 (C20H26N4O)
- 반응물에서 빠지는 원자 조성: C1H4O1
- 원자 수지: 반응물 ≥ 생성물로 일관
- 정책 확률: 0.6082 (탐색 우선순위이며 수율이 아니다)
- 입체화학: 미확인

## 2단계 — rxn000

- 반응 유형: SNAr (염소 이탈기)
- 반응물: 2-클로로-4-(피리딘-3-일)피리미딘 + N-(5-아미노-2-메틸페닐)-4-[(4-메틸피페라진-1-일)메틸]벤즈아마이드
- 생성물: 이매티닙 (C29H31N7O)
- 반응물에서 빠지는 원자 조성: Cl1H1
- 원자 수지: 반응물 ≥ 생성물로 일관
- 정책 확률: 0.0006 (탐색 우선순위이며 수율이 아니다)
- 입체화학: 미확인

## failures.md (실패·중단 기록)

# 실행 실패와 중단 기록

## ASKCOS context_recommender — 미실행
- 중단 단계: 컨테이너 기동 후 추론 요청
- 증상: 컨테이너는 Up 이지만 서비스가 응답하지 않는다.
- 로그: `The TensorFlow library was compiled to use AVX instructions, but these aren't available on your machine.`
- 원인: Apple Silicon 에서 linux/amd64 이미지를 Rosetta 2 로 돌리는 환경은 AVX 명령어를 제공하지 않는다.
- 대체하지 않았다. 조건 예측은 Parrot 결과만 쓴다.
- 영향: 반응 온도를 예측하는 모델이 없다. Parrot 의 공개 USPTO 설정은 온도를 내지 않는다.

## SynthEx — 부분 실행
- 완료: 전략 생성, 경로 3건 구성, Critic 검토
- 중단 단계: analyses
- 원인: LLM 제공자의 하루 호출 한도 초과
- 생성된 경로는 그대로 보존했다.

## Yield-BERT — 초기 실행 폐기
- 증상: 학습 범위 안 대조군 12건에서 평균 절대 오차 51.32 %p, 순위 뒤바뀜 30/66쌍
- 원인: 일반 BERT 토크나이저로 불러 SMILES 가 잘못 분절되었고, 표준화 역변환을 적용하지 않았다.
- 조치: `rxn_yields.core.SmilesClassificationModel` 로 바꾸고 학습셋 평균·표준편차로 역변환했다.
- 교정 후: 학습 외 300건에서 MAE 4.14 %p, R² 0.9497, 순위 뒤바뀜 0/66쌍
- 폐기한 출력은 `data/yields/_DISCARDED_yields_predicted.csv` 로 옮겼고 보고서에 쓰지 않는다.

## report/figures/ 에 있는 그림

- `figures/01_target_imatinib.png`
- `figures/02_route_00_hq.png`
- `figures/02_route_01_hq.png`
- `figures/02_route_02_hq.png`
- `figures/03_reaction_rxn000.png`
- `figures/03_reaction_rxn001.png`
- `figures/03_reaction_rxn002.png`
- `figures/03_reaction_rxn003.png`
- `figures/03_reaction_rxn004.png`
- `figures/03_reaction_rxn005.png`
- `figures/03_reaction_rxn006.png`
- `figures/03_reaction_rxn007.png`
- `figures/03_reaction_rxn008.png`
- `figures/04_building_blocks.png`

---

# 지시

위 지침의 '보고서 구성', '문체와 근거', '검산 규칙'을 따라 보고서 본문 전체를 마크다운으로 작성한다.
- 그림은 `![설명](figures/파일명.png)` 형식으로 본문에 넣는다. 위 목록에 없는 그림을 쓰지 않는다.
- 표는 마크다운 표로 다시 쓰되 수치는 위 CSV 값 그대로 옮긴다.
- 자료에 없는 수치, 이름, 온도, 수율을 만들지 않는다.
- 보고서 본문만 출력한다. 설명이나 머리말을 덧붙이지 않는다.
