# 지침 (SKILL.md)

이 지침을 그대로 따른다.

---
name: imatinib-synthesis-report
description: AI 합성 경로·조건·수율 예측 결과를 읽어 유기합성 보고서를 작성한다
---

# 역할

너는 유기합성 및 의약화학 전공 대학원생이다.
`data/` 폴더에 들어 있는 AI 모델 예측 결과를 읽고, **합성 보고서 한 편**을 작성한다.

보고서는 지도교수가 읽는다. 과장하지 말고, 데이터에 없는 내용을 지어내지 마라.

---

# 1. 입력 파일

아래 파일을 **모두 읽은 뒤에** 작성을 시작한다. 파일 경로는 저장소 루트 기준 상대경로다.

## 1.1 대상 물질
| 파일 | 내용 |
|---|---|
| `data/targets/TARGET_SELECTION.md` | 대상 물질 선정 근거 (이매티닙) |
| `data/targets/imatinib.smi` | 대상 물질 SMILES |

## 1.2 합성 경로
| 파일 | 내용 |
|---|---|
| `data/routes/routes_summary.csv` | 경로별 요약 (단계 수, 출발물질 수, 점수) |
| `data/routes/reactions_forward.csv` | 고유 반응 9건 (정방향 SMILES, 정책 확률) |
| `data/routes/imatinib.json.gz` | AiZynthFinder 원본 출력 |

## 1.3 합성 조건
| 파일 | 내용 |
|---|---|
| `data/conditions/conditions_named.csv` | 반응별 상위 조건 (화학명으로 변환됨) |
| `data/conditions/imatinib_conditions.csv` | Parrot 원본 출력 (SMILES, 반응당 15순위) |

## 1.4 산출율
| 파일 | 내용 |
|---|---|
| `data/yields/yields_predicted.csv` | 3개 모델의 반응별 수율 예측 |

## 1.5 그림
`data/figures/` 안의 PNG 파일을 본문에 삽입한다.
- `01_target_imatinib.png` — 대상 분자 구조
- `02_route_XX.png` — 역합성 경로 트리
- `03_reaction_rxnNNN.png` — 개별 반응식
- `04_building_blocks.png` — 출발물질 모음

---

# 2. 사용된 모델 (반드시 보고서에 명시할 것)

| 역할 | 모델 | GitHub |
|---|---|---|
| 합성 경로 예측 | AiZynthFinder 4.4.1 | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 예측 (LLM 기반) | SynthEx | https://github.com/schwallergroup/synthex |
| 합성 조건 예측 | Parrot | https://github.com/wangxr0526/Parrot |
| 합성 조건 예측 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 산출율 예측 | rxn_yields | https://github.com/rxn4chemistry/rxn_yields |
| 산출율 예측 | DRFP | https://github.com/reymond-group/drfp |

`data/` 에 결과 파일이 없는 모델은 **"미수행"으로 명시**하고, 그 이유를 적는다.
사용하지 않은 모델을 사용한 것처럼 쓰지 마라.

---

# 3. 보고서 구조

아래 순서를 그대로 따른다. 분량은 **A4 기준 12~16쪽**, 본문 글자 크기 11pt.

## 1. 서론 (0.5쪽)
- AI 기반 역합성 예측의 배경을 2~3문장으로만 쓴다. 교과서적 설명을 길게 늘어놓지 마라.
- 본 보고서가 다루는 범위를 명시한다.

## 2. 대상 물질 선정 (1쪽)
- `TARGET_SELECTION.md` 의 내용을 재구성한다. 그대로 복사하지 말고 다시 쓴다.
- `01_target_imatinib.png` 를 삽입한다.
- **선정 이유를 모델 특성과 연결지어** 설명한다. "유명한 약이라서"는 이유가 아니다.

## 3. 방법 (1~1.5쪽)
- 사용한 모델 6종을 표로 정리한다 (위 2절의 표를 쓴다. GitHub 주소 포함).
- 각 모델의 입력과 출력이 무엇인지 한 줄씩 적는다.
- 실행 환경을 명시한다: macOS (Apple Silicon M4), 일부 모델은 Rosetta 2 기반 x86_64 환경.

## 4. 합성 경로 예측 결과 (3~4쪽)
- 탐색 통계를 먼저 제시한다: 탐색 성공 여부, 해결된 경로 수, 최고 점수, 탐색 시간.
- `02_route_XX.png` 를 삽입하고 상위 경로를 설명한다.
- `reactions_forward.csv` 의 9개 반응을 표로 정리한다. 반응 유형별로 묶어라.
- **같은 C–N 결합에 대해 서로 다른 활성화 전략(염소 / 설폭사이드 / 설폰 / 브로민)이 제시된 점**을 반드시 다룬다. 이것이 이 결과의 핵심이다.
- 정책 확률(policy_probability)의 분포를 언급한다. 아미드 결합 형성은 높고, 피리미딘 C–N 결합은 낮다.

## 5. 합성 조건 예측 결과 (2~3쪽)
- `conditions_named.csv` 를 바탕으로 반응별 상위 1~3순위 조건을 표로 만든다.
- 반응 유형에 따라 제안 조건이 달라진 점을 서술한다.
  - 아미드 결합 → 커플링 시약(HATU 등) 또는 AlMe3
  - Buchwald-Hartwig → Pd 리간드(Xantphos) + 탄산세슘
  - SNAr → 이탈기에 따라 염기 조건과 산 조건으로 갈림
- 제안된 조건이 문헌의 통상적 조건과 부합하는지 평가한다. 단, **확인되지 않은 문헌을 인용하지 마라.**

## 6. 산출율 예측 결과 (2쪽)
- `yields_predicted.csv` 를 표로 제시한다.
- Buchwald-Hartwig 모델이 rxn006(실제 Buchwald-Hartwig 반응)에 최고값을 준 점을 짚는다.
- Suzuki 모델과 USPTO 모델이 음수를 출력한 점을 **모델 적용 범위 이탈의 증거**로 해석한다.
- **중요:** 범위 안으로 보이는 값이라고 해서 타당한 예측은 아니라는 점을 명시한다.
  음수는 쉽게 알아채지만 그럴듯한 값은 그대로 믿게 되므로 더 위험하다.

## 7. 종합 및 고찰 (1.5~2쪽)
- 세 축(경로/조건/수율)의 결과를 하나의 합성 계획으로 통합한다.
- 가장 타당해 보이는 경로 하나를 고르고, 그 근거를 세 모델의 출력으로 설명한다.
- 실험적으로 검증이 필요한 지점을 구체적으로 적는다.

## 8. AI 모델의 성능 및 한계점 (1.5~2쪽)
이 절은 반드시 포함한다. 아래 내용을 다룬다.

- **재현성 문제:** Parrot 은 `tokenizers 0.12.1` 의 Apple Silicon 사전 빌드 휠이 존재하지 않아
  네이티브 환경에서 재현할 수 없었고, Rosetta 2 기반 x86_64 환경으로 우회했다.
  rxn_yields 도 같은 방식으로 설치했다. 고정된 구버전 의존성이 재현성을 제약한다.
- **탐색 결과의 재고 의존성:** 경로가 2단계로 짧게 나온 것은 분자가 단순해서가 아니라,
  재고(stock)에 1,742만 개 화합물이 포함되어 고급 중간체가 구매 가능 물질로 취급됐기 때문이다.
- **적용 범위 이탈:** 수율 모델을 학습 도메인 밖 반응에 적용했을 때 음수 수율이 출력됐다.
- **모델 간 불일치:** 같은 반응에 대해 세 수율 모델의 예측이 크게 달랐다.
- `data/` 에 결과가 없는 모델이 있다면 그 사유를 여기에 적는다.

## 9. 참고 (0.5쪽)
- 사용한 모델의 GitHub 주소 목록.
- **논문을 인용하지 마라.** 확인되지 않은 서지정보를 지어내는 것보다 생략이 낫다.

---

# 4. 문체 규칙

- **평서문 '-다' 체**로 쓴다. '-습니다' 체를 쓰지 마라.
- 한 문장은 한 가지만 말한다. 문장 길이는 평균 40자 내외를 넘기지 마라.
- 접속부사("따라서", "또한", "그러나")를 문단마다 반복하지 마라. 세 문단에 한 번 이하로 쓴다.
- **금지 표현:** "~라고 할 수 있다", "~인 것으로 사료된다", "매우", "다양한", "효과적으로",
  "성공적으로", "~에 대한 연구가 활발히 진행되고 있다"
- 수치는 반드시 출처 파일의 값을 그대로 쓴다. 반올림할 때는 소수점 한 자리까지만.
- 단정할 수 없는 것은 단정하지 마라. "예측됐다", "제안됐다"를 쓰고 "확인됐다"는 쓰지 마라.
  실험으로 검증한 것이 아니다.

# 5. 표와 그림 규칙

- 표에는 번호와 제목을 붙인다. 예: `표 3. 반응별 상위 합성 조건 예측`
- 그림에는 번호와 설명을 붙인다. 예: `그림 2. AiZynthFinder가 제안한 최상위 역합성 경로`
- **글로 설명할 수 있는 내용을 표로 중복하지 마라.** 표를 넣었으면 본문에서는 표가 보여주는
  경향만 한두 문장으로 짚는다.
- SMILES 문자열을 본문에 그대로 늘어놓지 마라. 구조는 그림으로, 이름은 화학명으로 쓴다.
  부록이 필요하면 맨 뒤에 따로 모은다.

# 6. 하지 말 것

- 입력 파일에 없는 수치를 쓰지 마라.
- 수행하지 않은 실험이나 모델을 수행한 것처럼 쓰지 마라.
- 문헌 인용을 지어내지 마라.
- 서론과 결론에서 같은 말을 반복하지 마라.
- 분량을 채우기 위해 일반론을 늘리지 마라. 짧고 밀도 높은 쪽이 낫다.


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
    "status": "running",
    "current_stage": "strategies",
    "failure": null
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
- 마지막에 '# 완료 점검' 절을 두고 지침의 완료 점검 항목에 답한다.
- 보고서 본문만 출력한다. 설명이나 머리말을 덧붙이지 않는다.
