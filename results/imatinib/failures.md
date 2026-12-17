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
