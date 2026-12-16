#!/usr/bin/env python
"""
rxn_yields 사전학습 모델로 반응 수율을 예측한다. (v2 — 체크포인트 자동 탐색)

반드시 yields-env 에서 실행:
    conda activate yields-env
    cd ~/synthesis_project/aizynth_data
    python predict_yields.py

입력:  reactions_forward.csv
출력:  yields_predicted.csv
"""
import os
import sys
import glob
import pandas as pd

HOME = os.path.expanduser("~")
PROJ = os.path.join(HOME, "synthesis_project")
CSV_IN = os.path.join(PROJ, "aizynth_data", "reactions_forward.csv")
CSV_OUT = os.path.join(PROJ, "aizynth_data", "yields_predicted.csv")
MODELS = os.path.join(PROJ, "rxn_yields", "trained_models")


def find_checkpoints():
    """config.json 을 가진 디렉토리를 실제 모델 경로로 본다."""
    found = {}
    for cfg in glob.glob(os.path.join(MODELS, "**", "config.json"), recursive=True):
        ckpt = os.path.dirname(cfg)
        rel = os.path.relpath(ckpt, MODELS)
        parts = rel.split(os.sep)
        family = parts[0]                      # uspto / buchwald_hartwig / suzuki_miyaura
        variant = parts[1] if len(parts) > 1 else parts[0]
        found.setdefault(family, []).append((variant, ckpt))
    return found


def choose(found):
    """패밀리별로 대표 모델 하나씩 고른다. 'randomized'(대조군)는 피한다."""
    chosen = []
    for family, items in sorted(found.items()):
        items = sorted(items)
        pick = None
        # uspto 는 gram 스케일 random split 을 우선
        for variant, ckpt in items:
            if family == "uspto":
                if "gram_random_test" in variant and "randomized" not in variant:
                    pick = (f"{family}:{variant}", ckpt)
                    break
            else:
                if "randomized" not in variant:
                    pick = (f"{family}:{variant}", ckpt)
                    break
        if pick is None and items:
            pick = (f"{family}:{items[0][0]}", items[0][1])
        if pick:
            chosen.append(pick)
    return chosen


def main():
    if not os.path.exists(CSV_IN):
        sys.exit(f"입력 파일 없음: {CSV_IN}")

    found = find_checkpoints()
    if not found:
        sys.exit(f"config.json 을 가진 모델 디렉토리를 찾지 못함: {MODELS}")

    print("=== 발견된 모델 패밀리 ===")
    for fam, items in sorted(found.items()):
        print(f"  {fam}: {len(items)}개 체크포인트")

    chosen = choose(found)
    print("\n=== 사용할 모델 ===")
    for label, path in chosen:
        print(f"  {label}")
        print(f"    {path}")

    df = pd.read_csv(CSV_IN)
    rxns = df["reaction_smiles"].astype(str).tolist()
    print(f"\n반응 {len(rxns)}건 로드\n")

    try:
        from rxnfp.models import SmilesClassificationModel
    except Exception as e:
        sys.exit(f"rxnfp import 실패 — yields-env 확인 필요.\n{e}")

    out = df[["rxn_id", "reaction_smiles"]].copy()
    ok = 0

    for label, path in chosen:
        short = label.split(":")[0]
        print(f"--- {label} 로드 중 ---")
        try:
            model = SmilesClassificationModel(
                "bert", path, num_labels=1,
                args={"regression": True}, use_cuda=False,
            )
            preds = model.predict(rxns)[0]
        except Exception as e:
            print(f"[실패] {label}: {type(e).__name__}: {e}\n")
            continue
        out[f"{short}_raw"] = [float(p) for p in preds]
        out[f"{short}_yield_%"] = [round(float(p) * 100, 1) for p in preds]
        ok += 1
        print(f"[완료] {label}\n")

    out.to_csv(CSV_OUT, index=False)

    cols = ["rxn_id"] + [c for c in out.columns if c.endswith("yield_%")]
    print("=" * 78)
    if ok:
        print(out[cols].to_string(index=False))
    else:
        print("성공한 모델이 없습니다.")
    print("=" * 78)
    print(f"저장: {CSV_OUT}  (성공 모델 {ok}개)")
    print("\n[해석 주의] 학습 분포에 맞춰 정규화된 회귀 예측이다.")
    print("100% 초과나 음수는 외삽 구간을 뜻한다.")
    print("보고서에는 절대값보다 반응 간 상대 비교와 모델 간 불일치를 근거로 쓸 것.")


if __name__ == "__main__":
    main()
