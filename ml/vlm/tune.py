"""하이퍼파라미터 튜닝. 설정은 ml/vlm/config.py의 TuneConfig에 있다.

방식
- 기준 실험 하나(base)와, 항목을 한 번에 하나씩만 바꾼 실험들을 차례로 돌린다.
  → 결과가 달라지면 그 항목 때문이라고 말할 수 있다.
- 실험마다 `python -m ml.vlm.train`을 따로 실행한다(GPU 메모리가 실험 사이에 완전히 비워진다).
- 이미 끝난 실험(adapter_last가 있는 폴더)은 건너뛴다. 중간에 멈춘 실험은 폴더가 남아 있으면
  실패로 처리되니(ml/vlm/train.py), 그 실험 폴더를 확인해 정리한 뒤 같은 명령으로 다시 돌린다.
- 실험이 하나 끝날 때마다 ml/runs/<튜닝 이름>/summary.csv 를 다시 쓴다.
- 실험들은 mlflow에 튜닝 이름으로 묶여 올라간다. 곡선을 겹쳐 보려면: python -m ml.vlm.tracking

결과: ml/runs/<튜닝 이름>/
  tune_config.json        튜닝 설정 기록
  summary.csv             실험별 비교 표 (compare_by 기준으로 좋은 순)
  base/, lr-5e-05/, ...   실험별 학습 결과 (ml/vlm/train.py의 결과 폴더와 같은 구성)

실행 (프로젝트 최상단에서)
  python -m ml.vlm.tune                  # 계획만 출력한다. 학습하지 않는다.
  python -m ml.vlm.tune --run            # 실제로 실험을 차례로 돌린다
  python -m ml.vlm.tune --run --only lr lora_r    # 일부 항목만
  python -m ml.vlm.tune --summary        # 지금까지 끝난 실험으로 비교 표만 다시 만든다
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from dataclasses import asdict, fields
from pathlib import Path

import paths

from ml.vlm.config import DEFAULTS, SELECT_BY_CHOICES, TUNE, Config, TuneConfig
from ml.vlm.metrics import METRIC_KEYS, score_from_row

# 지표 열은 val_history.csv와 같은 이름이다(ml/vlm/metrics.py의 METRIC_KEYS).
SUMMARY_COLUMNS = ["experiment", "changed", "value", "status", "minutes", "last_loss", "best_progress", "score", *METRIC_KEYS]
# print_plan에 보일 상태(run_status의 값마다). 폴더만 남은 실험은 돌려도 train이 멈춘다.
PLAN_TEXT = {"done": "끝남(건너뜀)", "unfinished": "중단됨(폴더 확인 필요)", "not_run": "대기"}


def value_text(value) -> str:
    """폴더 이름·명령줄에 쓸 값 표기."""
    return f"{value:g}" if isinstance(value, float) else str(value)


def plan(tcfg: TuneConfig, only: list[str] | None = None) -> list[dict]:
    """돌릴 실험 목록. 각 실험: {experiment, changed, value, overrides}"""
    known = {f.name for f in fields(Config)}
    for key in list(tcfg.base) + list(tcfg.search):
        if key not in known:
            raise SystemExit(f"Config에 없는 항목이다: {key}")
    if tcfg.compare_by not in SELECT_BY_CHOICES:
        raise SystemExit(f"compare_by는 {SELECT_BY_CHOICES} 중 하나여야 한다: {tcfg.compare_by}")
    for key in only or []:
        if key not in tcfg.search:
            raise SystemExit(f"--only {key}: TuneConfig.search에 없는 항목이다. 있는 항목: {list(tcfg.search)}")

    experiments = [{"experiment": "base", "changed": "", "value": "", "overrides": dict(tcfg.base)}]
    for key, candidates in tcfg.search.items():
        if only and key not in only:
            continue
        baseline = tcfg.base.get(key, getattr(DEFAULTS, key))
        for value in candidates:
            if value == baseline:
                continue
            overrides = dict(tcfg.base)
            overrides[key] = value
            if key == "lora_r" and tcfg.lora_alpha_follows_r:
                overrides["lora_alpha"] = value
            experiments.append({"experiment": f"{key}-{value_text(value)}", "changed": key,
                                "value": value_text(value), "overrides": overrides})
    return experiments


def command(tcfg: TuneConfig, exp: dict) -> list[str]:
    """실험 하나를 돌리는 명령."""
    cmd = [sys.executable, "-m", "ml.vlm.train", "--name", f"{tcfg.name}/{exp['experiment']}"]
    if "mlflow_experiment" not in exp["overrides"]:
        cmd += ["--mlflow_experiment", tcfg.name]      # mlflow 화면에서 이 튜닝의 실험들이 한 묶음으로 보인다
    for key, value in exp["overrides"].items():
        if value is None:
            continue
        cmd.append(f"--{key}")
        if isinstance(value, (tuple, list)):
            cmd.extend(str(v) for v in value)
        else:
            cmd.append(value_text(value))
    return cmd


def read_rows(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def run_status(run_dir: Path) -> str:
    """실험 폴더의 상태: done(adapter_last가 있음) | unfinished(폴더만 있음) | not_run"""
    if (run_dir / "adapter_last").exists():
        return "done"
    return "unfinished" if run_dir.exists() else "not_run"


def collect(tcfg: TuneConfig, exp: dict, status: str | None = None) -> dict:
    """실험 폴더에서 결과 한 줄을 읽는다. 지표는 가장 좋았던 검증(adapter_best를 저장한 때)의 값이다."""
    run_dir = tcfg.run_dir / exp["experiment"]
    row = {c: "" for c in SUMMARY_COLUMNS}
    row.update(experiment=exp["experiment"], changed=exp["changed"], value=exp["value"])
    row["status"] = status or run_status(run_dir)

    log = read_rows(run_dir / "log.csv")
    if log:
        row["minutes"] = log[-1]["minutes"]
        row["last_loss"] = log[-1]["loss"]
    best = [r for r in read_rows(run_dir / "val_history.csv") if r["best"] == "1"]
    if best:
        b = best[-1]
        row["best_progress"] = b["progress"]
        row["score"] = round(score_from_row(b, tcfg.compare_by), 4)   # 학습 중 어댑터 고르기와 같은 계산(ml/vlm/metrics.py)
        for c in METRIC_KEYS:
            row[c] = b.get(c, "")   # 예전 실행의 val_history.csv에는 없는 열이 있을 수 있다
    return row


def write_summary(tcfg: TuneConfig, rows: list[dict]) -> Path:
    """비교 표 저장. 점수가 있는 실험을 좋은 순으로, 없는 실험은 뒤에."""
    rows = sorted(rows, key=lambda r: (r["score"] == "", -(r["score"] or 0)))
    path = tcfg.run_dir / "summary.csv"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=SUMMARY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return path


def print_summary(tcfg: TuneConfig, rows: list[dict]) -> None:
    rows = sorted(rows, key=lambda r: (r["score"] == "", -(r["score"] or 0)))
    print(f"\n===== 튜닝 비교 ({tcfg.name}, 기준: {tcfg.compare_by}) =====")
    print(f"{'실험':<22}{'상태':<12}{'분':>8}{'점수':>9}{'감지율':>9}{'오경보율':>9}{'위험F1':>9}{'매크로F1':>9}")
    for r in rows:
        print(f"{r['experiment']:<22}{r['status']:<12}{r['minutes']:>8}{r['score']:>9}{r['detection_rate']:>9}"
              f"{r['false_alarm_rate']:>9}{r['danger_f1']:>9}{r['macro_f1']:>9}")


def print_plan(tcfg: TuneConfig, experiments: list[dict]) -> None:
    print(f"[튜닝] 이름 {tcfg.name} / 실험 {len(experiments)}개 / 결과 폴더 {tcfg.run_dir}")
    print(f"[튜닝] 모든 실험에 적용: {tcfg.base}")
    for i, exp in enumerate(experiments, 1):
        state = PLAN_TEXT[run_status(tcfg.run_dir / exp["experiment"])]
        change = f"{exp['changed']}={exp['value']}" if exp["changed"] else "기준"
        print(f"  {i}. {exp['experiment']:<22}{change:<24}{state}")
        print(f"     {' '.join(command(tcfg, exp)[1:])}")


def run(tcfg: TuneConfig, experiments: list[dict]) -> list[dict]:
    """실험을 차례로 돌린다. 끝난 실험은 건너뛴다."""
    tcfg.run_dir.mkdir(parents=True, exist_ok=True)
    (tcfg.run_dir / "tune_config.json").write_text(json.dumps(asdict(tcfg), ensure_ascii=False, indent=2), encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8")

    status: dict[str, str] = {}
    for i, exp in enumerate(experiments, 1):
        name = exp["experiment"]
        if run_status(tcfg.run_dir / name) == "done":
            print(f"[튜닝] ({i}/{len(experiments)}) {name}: 이미 끝났다. 건너뛴다.")
        else:
            print(f"\n[튜닝] ({i}/{len(experiments)}) {name} 시작")
            code = subprocess.run(command(tcfg, exp), cwd=paths.PROJECT_DIR, env=env).returncode
            if code != 0:
                status[name] = f"failed({code})"
                print(f"[튜닝] {name} 실패 (종료 코드 {code})")
        rows = [collect(tcfg, e, status.get(e["experiment"])) for e in experiments]
        write_summary(tcfg, rows)
        if name in status and tcfg.stop_on_failure:
            break
    return rows


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="하이퍼파라미터 튜닝 (설정: ml/vlm/config.py의 TuneConfig)")
    parser.add_argument("--run", action="store_true", help="실제로 실험을 돌린다. 없으면 계획만 출력")
    parser.add_argument("--summary", action="store_true", help="끝난 실험으로 비교 표만 다시 만든다")
    parser.add_argument("--only", nargs="+", default=None, help="search 중 이 항목만 (기준 실험은 항상 포함)")
    parser.add_argument("--name", default=None, help="튜닝 이름(생략하면 TuneConfig.name)")
    args = parser.parse_args()

    tune_config = TUNE
    if args.name:
        tune_config.name = args.name
    todo = plan(tune_config, args.only)

    if args.summary:
        result = [collect(tune_config, e) for e in todo]
        print(f"[튜닝] 비교 표 저장: {write_summary(tune_config, result)}")
        print_summary(tune_config, result)
    elif args.run:
        print_plan(tune_config, todo)
        result = run(tune_config, todo)
        print_summary(tune_config, result)
        print(f"[튜닝] 비교 표: {tune_config.run_dir / 'summary.csv'}")
    else:
        print_plan(tune_config, todo)
        print("\n계획만 출력했다. 실제로 돌리려면: python -m ml.vlm.tune --run")
