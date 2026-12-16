# 이매티닙(Imatinib) AI 합성 경로 예측

AI 모델을 이용해 이매티닙의 합성 경로, 합성 조건, 산출율을 예측하고
그 결과를 보고서로 정리한 프로젝트다.

## 구조

```
.
├── skill/SKILL.md      solar pro4 가 읽는 보고서 작성 지시서
├── data/
│   ├── targets/        대상 물질과 선정 근거
│   ├── routes/         합성 경로 예측 결과
│   ├── conditions/     합성 조건 예측 결과
│   ├── yields/         산출율 예측 결과
│   └── figures/        구조 이미지
├── scripts/            결과 추출·가공 스크립트
├── docs/               환경 설치 기록
└── report/             최종 보고서
```

## 사용한 모델

| 역할 | 모델 | GitHub |
|---|---|---|
| 합성 경로 | AiZynthFinder 4.4.1 | https://github.com/MolecularAI/aizynthfinder |
| 합성 경로 | SynthEx | https://github.com/schwallergroup/synthex |
| 합성 조건 | Parrot | https://github.com/wangxr0526/Parrot |
| 합성 조건 | ASKCOS context_recommender | https://gitlab.com/mlpds_mit/askcosv2/context_recommender |
| 산출율 | rxn_yields | https://github.com/rxn4chemistry/rxn_yields |
| 산출율 | DRFP | https://github.com/reymond-group/drfp |

## 실행 환경

macOS Sequoia 15.7.4 / Apple Silicon M4 / 16GB
Parrot 과 rxn_yields 는 Rosetta 2 기반 x86_64 conda 환경에서 실행했다.
자세한 내용은 `docs/SETUP_REPORT.md` 참조.

## 보고서 생성

`skill/SKILL.md` 를 solar pro4 에 입력하면 `data/` 의 결과를 읽어 보고서를 작성한다.
