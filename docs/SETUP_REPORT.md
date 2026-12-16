# 환경 설치 결과

3개 모델 모두 설치와 추론 검증까지 완료했다. Parrot 은 PLAN A 가 실패하고 **PLAN B (Rosetta osx-64, Python 3.8)** 로 성공했다.

## 성공한 것
- DRFP / rxn-env / drfp 0.3.7 (python 3.11) / `DRFP OK, shape: (2048,) sum: 12`
- AiZynthFinder / aizynth-env / aizynthfinder 4.4.1 (python 3.11) / `aizynthcli --help` 정상, 아스피린 역합성 `Done with CC(=O)Oc1ccccc1C(=O)O in 4.98 s and is solved`, `routes found: True`, `number of routes: 12`
  - 설치 중 문제와 조치 (아래 "참고: AiZynthFinder" 참조): pyarrow 26.0.1 <-> numpy 1.26.4 충돌 -> `pyarrow==20.0.0` 으로 낮춤 (1회 시도로 해결)
- Parrot / parrot_env / **PLAN B** (x86_64 Rosetta) / CPU 추론 성공
  - python 3.8.20, torch 1.13.1, **transformers 4.18.0**, **simpletransformers 0.63.6**, tokenizers 0.12.1, rdkit 2023.03.3, numpy 1.21.6, pandas 1.3.5
  - 검증 B-1: `platform.machine()` = `x86_64`, 고정 버전 2개 일치, `pip check` = `No broken requirements found.`
  - 체크포인트 5종 다운로드·압축 해제 완료 (구글 드라이브 할당량 문제 없음)
  - CPU 추론 (`--gpu -1`) 1건 성공 (아래 "Parrot 추론 결과" 참조). 동일 입력으로 두 번 실행했을 때 top-1 점수가 `-1.0629` 로 같았다.

## 실패한 것
- 최종적으로 실패한 패키지는 없다. 아래는 Parrot 설치 과정에서 실패했다가 해결한 시도들이다.
- `conda env create -f envs_cpu.yaml` (STEP 3 최초 시도): 실패. Linux x86_64 전용 export 라 `PackagesNotFoundError: _libgcc_mutex==0.1=main` (osx-arm64).
- PLAN A (arm64 네이티브, Python 3.10): 실패. 아래 "Parrot 설치 경위" 참조.
- PLAN B 1차 시도: Rosetta 2 미설치로 중단. 사용자가 Rosetta 2 를 설치한 뒤 재개해서 성공.

## Parrot 설치 경위

### 최초 시도: `conda env create -f envs_cpu.yaml` — 실패
```
Platform: osx-arm64
Solving environment: failed

PackagesNotFoundError: The following packages are not available from current channels:

  - _libgcc_mutex==0.1=main
```
- `envs_cpu.yaml` 은 Linux x86_64 전용 export 이다. Linux 전용 패키지와 Python 3.7 / PyTorch 1.13.1 / rdkit 2020.09 의 build 문자열이 고정되어 있어 osx-arm64 에서는 해석되지 않는다.
- yaml 의 환경 이름은 `parrot_cpu_env` 로 지시문의 `parrot_env` 와 달랐다. 이후 후속 지시문에 따라 yaml 을 쓰지 않고 `parrot_env` 를 새로 만들었다.

### PLAN A (arm64 네이티브, Python 3.10) — 실패
- `conda create -n parrot_env python=3.10`, `conda install -c conda-forge rdkit`, `pip install torch` (CPU 인덱스, torch 2.14.1) 까지는 성공.
- `pip install "transformers==4.18.0" "simpletransformers==0.63.6"` 에서 실패.
- 원인: transformers 4.18.0 이 `tokenizers>=0.11.1,<0.13,!=0.11.3` 을 요구한다. pip 이 `tokenizers 0.12.1` 의 sdist (`tokenizers-0.12.1.tar.gz`) 를 받아 Rust 소스 빌드를 시도했다. cp310 / macOS arm64 용 휠이 없다.
- 에러 핵심:
  ```
  running build_rust
  error: can't find Rust compiler
  ERROR: Failed building wheel for tokenizers
  Failed to build tokenizers
  error: failed-wheel-build-for-install
  ```
- 에러 전문: `~/synthesis_project/logs/parrot_planA_tokenizers_error.log`
- 지시문대로 Rust 는 설치하지 않았고 PLAN B 로 넘어갔다.
- **AI 모델의 한계점 재료:** 고정된 구버전 의존성 (transformers 4.18.0, 2022년 -> `tokenizers 0.12.1`) 이 Apple Silicon 용 사전 빌드 휠을 제공하지 않는다. 그래서 최신 맥에서는 원 저자의 버전 조합을 네이티브로 재현할 수 없고, x86_64 에뮬레이션으로 우회해야 했다.

### PLAN B (Rosetta osx-64, Python 3.8) — 성공
- 1차 시도에서는 Rosetta 2 가 없어 `bad CPU type in executable` 로 중단. (`arch -x86_64 /usr/bin/true` 도 실패, `/Library/Apple/usr/share/rosetta` 없음.)
- 사용자가 Rosetta 2 를 설치한 후 재개: x86_64 확인 -> `pip install torch==1.13.1` -> `transformers==4.18.0` (tokenizers 0.12.1 은 cp38 macosx x86_64 휠로 정상 설치) -> `simpletransformers==0.63.6` -> `gdown pandas scikit-learn tqdm pyyaml`.
- 이 시점의 conda 환경 `parrot_env` 는 PLAN B 1차 시도에서 만든 osx-64 / Python 3.8 환경을 재생성 없이 그대로 사용했다.

### 추론 단계에서 추가로 설치한 패키지와 이유
PLAN B 지시문의 패키지 목록만으로는 `inference.py` 가 실행되지 않았다. 최소 환경이라 원 저자의 `envs_cpu.yaml` 에 있던 의존성이 빠져 있었기 때문이다. 에러를 하나씩 해결했다. 모두 yaml 에 고정되어 있던 버전을 따랐다. **고정 대상인 transformers / simpletransformers / tokenizers / torch 는 매 단계에서 변하지 않음을 확인했다.**

| 순서 | 에러 | 원인 | 조치 |
|---|---|---|---|
| 1 | `ModuleNotFoundError: pandarallel` | 최소 환경에 누락 | `pandarallel==1.6.3`, `tensorboardx==2.5.1`, `rxnfp==0.1.0`, `bertviz==1.4.0`, `ipython` (`--dry-run` 으로 transformers 계열이 안 바뀌는 것을 먼저 확인) |
| 2 | `AttributeError: module 'numpy' has no attribute 'typeDict'` | 1번에서 rxnfp 가 scipy 를 1.4.1 로 낮췄는데, scipy 1.4.1 은 numpy 1.24 에서 제거된 `np.typeDict` 를 씀 | `numpy==1.21.6` (yaml 은 1.21.5) |
| 3 | `ModuleNotFoundError: seaborn` | 최소 환경에 누락 | `seaborn==0.12.1` |
| 4 | `AttributeError: 'DataFrame' object has no attribute 'append'` | pandas 2.0.3 에서 `DataFrame.append` 제거 (Parrot 코드가 사용) | `pandas==1.3.5` (yaml 고정값) |
| 5 | `pip check`: `streamlit 1.40.1 requires pandas>=1.4.0` | 4번의 부작용 | `streamlit==1.16.0` (yaml 고정값). `pip check` 정상화 |

- 에러 종류는 매번 달랐고, 같은 종류가 3회 반복된 적은 없다. `--force`, `--no-deps`, `--ignore-installed` 는 사용하지 않았다. Rust 도 설치하지 않았다.
- 설치하지 않은 패키지: `rdchiral`, `rxnmapper`, `xmltodict` 는 import 감사에서 누락으로 나왔지만 `preprocess_script` 전처리 코드용으로 보이며, 추론 경로에서는 필요하지 않았다. 학습·전처리 스크립트를 돌릴 때는 추가 설치가 필요할 수 있다.

### 알려진 경고 (추론에는 영향 없음)
- 추론 실행 시 `RuntimeError: module compiled against API version 0xf but this version of numpy is 0xe` 가 stderr 에 여러 번 찍힌다. 출처는 `import rdkit.Chem` 으로 확인했다 (pandas, torch, scipy, sklearn, pyarrow, datasets 는 0건).
- conda-forge 의 rdkit 2023.03.3 이 더 새로운 numpy API 로 빌드되어 numpy 1.21.6 과 맞지 않는 모듈이 있다는 경고다. 추론은 exit 0 으로 끝나고 `Chem.MolToSmiles` 도 정상 동작한다. rdkit 의 numpy 연동 기능 (예: fingerprint -> numpy 배열) 은 이 환경에서 실패할 수 있다.
- 로그 가독성을 위해 필요하면 `2>/dev/null` 또는 `grep -v "API version"` 로 걸러낼 수 있다.

## Parrot 추론 결과 (CPU, `--gpu -1`, 반응 1건)
입력: `test_files/input_one.txt` (= `input_demo.txt` 첫 줄, 벤질 보호기 제거 반응). 출력: `test_files/predicted_conditions_cpu.csv`. 상위 5건 (top-k, catalyst1, solvent1, solvent2, reagent1, score):

```
top-1, [Pd], C1CCOC1 (THF), CO (MeOH), -,  -1.0629
top-2, [Pd], C1CCOC1 (THF), CO (MeOH), Cl, -2.4242
top-3, [Pd], CO (MeOH),     -,         -,  -2.6985
top-4, [Pd], CO (MeOH),     -,         Cl, -3.3522
top-5, [Pd], CCOC(C)=O (EtOAc), CO (MeOH), -, -3.4058
```
(top-13 에는 `[H][H]` 수소가 나온다.) 반응이 벤질 에테르의 수소화분해라서, Pd 촉매와 THF/MeOH 용매가 상위에 오른 것은 화학적으로 타당하다. 15개 후보 전체는 CSV 에 있다.

## 설치된 conda 환경 목록
```
# conda environments:
#
base                 *   /opt/miniconda3
aizynth-env              /opt/miniconda3/envs/aizynth-env
ml_class                 /opt/miniconda3/envs/ml_class
parrot_env               /opt/miniconda3/envs/parrot_env
rxn-env                  /opt/miniconda3/envs/rxn-env
```
(`ml_class` 는 작업 이전부터 있던 환경이다. 이 작업으로 만든 환경은 rxn-env, aizynth-env, parrot_env 3개이다.)

## 디스크 사용량
```
762M	~/synthesis_project/aizynth_data
 32K	~/synthesis_project/logs
3.8G	~/synthesis_project/Parrot   (dataset 3.1G, outputs 약 515M)
776K	~/synthesis_project/setup.log
```

## 다음 단계에 필요한 정보
- AiZynthFinder config.yml 경로: `/Users/leechaeeun/synthesis_project/aizynth_data/config.yml`
- Parrot 체크포인트 경로 (`/Users/leechaeeun/synthesis_project/Parrot/outputs/` 아래):
  - `Parrot_train_in_USPTO_Condition_enhance/` (조건 예측 모델, `pytorch_model.bin`). 추론에 쓰는 모델이다.
  - `best_rcm_model_pretrain/`, `best_mlm_uspto_pretrain/` (사전학습 모델)
  - 데이터셋: `/Users/leechaeeun/synthesis_project/Parrot/dataset/` (`source_dataset/USPTO_condition_final`, `pretrain_data`)
- 각 모델 추론 실행 커맨드 (그대로 복사해서 실행 가능):
  - DRFP:
    ```bash
    source /opt/miniconda3/etc/profile.d/conda.sh && conda activate rxn-env
    python -c "from drfp import DrfpEncoder; print(DrfpEncoder.encode(['CC(=O)O.CCO>>CC(=O)OCC'])[0].shape)"
    ```
  - AiZynthFinder:
    ```bash
    source /opt/miniconda3/etc/profile.d/conda.sh && conda activate aizynth-env
    cd ~/synthesis_project/aizynth_data
    aizynthcli --config config.yml --smiles test_smiles.txt --output test_output.json.gz
    ```
  - Parrot (CPU, x86_64 Rosetta). 입력 파일은 줄마다 반응 SMILES 하나(`반응물>>생성물`)인 txt 이다:
    ```bash
    source /opt/miniconda3/etc/profile.d/conda.sh && conda activate parrot_env
    cd ~/synthesis_project/Parrot
    python inference.py --config_path configs/config_inference_use_uspto.yaml \
                        --input_path test_files/input_one.txt \
                        --output_path test_files/predicted_conditions_cpu.csv \
                        --num_workers 1 \
                        --inference_batch_size 1 \
                        --gpu -1 2>&1 | grep -v "API version"
    ```
    여러 건은 입력 파일에 줄을 추가하고 `--num_workers` / `--inference_batch_size` 를 늘리면 된다.
- 주의사항:
  - `parrot_env` 는 `conda config --env --set subdir osx-64` 가 설정되어 있어, 이 환경에서 `conda install` 을 하면 항상 osx-64 패키지를 받는다.
  - `parrot_env` 에서 pip 으로 패키지를 추가할 때는 `transformers 4.18.0`, `simpletransformers 0.63.6`, `tokenizers 0.12.1`, `torch 1.13.1`, `numpy 1.21.6`, `pandas 1.3.5` 가 바뀌지 않는지 `--dry-run` 으로 먼저 확인하고, 설치 후 `pip check` 를 돌릴 것.
  - Parrot 이 호출하는 `simpletransformers` 는 `__version__` 속성이 없다. 버전은 `importlib.metadata.version('simpletransformers')` 로 확인한다. (지시문의 검증 커맨드는 이 때문에 에러가 났다.)
