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
| `max_tokens` | **32000** (보고서가 중간에 잘리지 않게 한다) |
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
10. **검산과 변환** `python skill/synthesis-report/scripts/check_numbers.py --report report/report.md --dir results/<이름>`가 근거 없는 수치를 보고하지 않을 때까지, `report.md`의 수치를 `summary.json`과 `tables/`에서 다시 가져온다. 통과한 뒤 `md_to_docx.py`로 변환한다.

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

**셋 다 "예"일 때만** 그 값을 수율로 보고한다. 하나라도 "아니오"이면 원시 수치는 표에 진단값으로만 두고, 보고 수율은 "예측하지 못함"으로 쓴다. 적용 가능한 경우에도 나무 간 표준편차가 예측값에 맞먹으면 그 사실을 함께 쓴다.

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
12. "~하지 않는다", "~해야 한다"로 끝나는 지시문이 본문에 없다.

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
| 8. AI 모델의 성능 및 한계점 | 재현성, 재고 의존성, 적용 범위 이탈, 모델 간 불일치, 미수행 모델, 점수의 해석 | 표 |
| 9. 참고 | 모델 저장소와 버전 | 표 |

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
- **화합물 이름을 줄이거나 바꾸지 않는다.** 자료에 영문 이름만 있으면 그 영문을 그대로 쓰거나 한 글자도 빼지 않고 옮긴다. 비슷해 보이는 짧은 이름으로 대체하면 다른 물질이 된다. 예를 들어 자료의 `pyridin-3-ylboronic acid`를 "피롤"로 줄여 쓰면 안 된다. 옮긴 이름이 확실하지 않으면 영문 원문을 괄호로 함께 적는다.
- SynthEx 의 Critic 검토 의견에 나오는 화합물과 반응 이름은 그 기록의 표현을 그대로 옮긴다.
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
  - 나쁜 예: "3번 절차의 검증을 통해 확인하였다." / "검토 플래그는 아래 표에 표시하였다."
  - 좋은 예: "모든 반응물이 재고 전구체이거나 앞 단계 생성물인지 확인하였다." / "아래 조합은 성분끼리 반응한다."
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
