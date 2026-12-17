# 실행 실패와 중단 기록

## ASKCOS context_recommender — 환경을 바꿔 실행

### 1차 시도 (Apple Silicon) — 실패
- 중단 단계: 컨테이너 기동 후 추론 요청
- 증상: 컨테이너는 Up 이지만 서비스가 응답하지 않았다.
- 로그: `The TensorFlow library was compiled to use AVX instructions, but these aren't available on your machine.`
- 원인: Apple Silicon 에서 linux/amd64 이미지를 돌리는 환경에서는 AVX 명령어를 쓸 수 없었다. Docker Desktop 의 Rosetta 2 와 OrbStack 의 자체 에뮬레이션에서 각각 `grep -c avx /proc/cpuinfo` 가 0 이었다.

### 2차 시도 (x86_64 리눅스) — 성공
- 환경: GitHub Codespaces. 같은 확인 명령에서 AVX 가 2 로 나왔다.
- 추가로 필요했던 것: 기본 Dockerfile 은 코드만 넣는다. `scripts/download_trained_models.sh` 로 학습된 가중치를 따로 내려받기 전에는 `app/resources/models/context/v1/model.json` 을 찾지 못해 요청이 HTTP 500 으로 떨어졌다.
- 결과: 반응 9건 전부에 대해 상위 3개 조건을 받았다. 원본은 `raw/askcos_raw.json`, 정리본은 `tables/askcos_top3.csv` 에 있다.
- 응답의 역할 이름표가 화학적 역할과 어긋났다. 9건 전부에서 용매가 `REAGENT` 칸에, 시약이 `SOLVENT` 칸에 나왔다. 화합물 정체를 기준으로 다시 분류한 값이 `tables/askcos_top3.csv` 의 `solvent`·`reagent`·`catalyst` 열이다.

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
- 폐기한 출력은 `data/yields/_DISCARDED_yields_predicted.csv` 로 옮겼다. 교정 전 값은 이후 어느 집계에도 반영하지 않았다.
