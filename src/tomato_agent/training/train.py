"""Train YOLO on the tomato dataset and log everything to MLflow.

Usage (from the project root):
    python -m tomato_agent.training.train                                   # full training
    python -m tomato_agent.training.train --config configs/train_smoke.yaml # 1-epoch check

One MLflow run contains:
    params    : the whole training config + data version + git commit
    metrics   : losses and mAP after every epoch, final per-class AP50
    artifacts : config file, data stats, best.pt weights, plots (confusion matrix, curves)
"""

import argparse
import hashlib
import subprocess
from pathlib import Path

import mlflow
import yaml
from ultralytics import YOLO, settings

from tomato_agent.training.config import load_config
from tomato_agent.training.mlflow_setup import setup_mlflow

RUNS_DIR = Path("runs")


def mlflow_safe(name: str) -> str:
    """MLflow forbids '(' and ')' in metric names: 'metrics/mAP50(B)' -> 'metrics/mAP50_B'."""
    return name.replace("(", "_").replace(")", "")


def git_commit() -> str:
    """Current commit hash, with '-dirty' if there are uncommitted changes."""
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"],
                                capture_output=True, text=True, check=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"],
                               capture_output=True, text=True, check=True).stdout.strip()
        return f"{commit}-dirty" if dirty else commit
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def data_version(lock_path: str | Path = "dvc.lock") -> str:
    """Short fingerprint of the processed dataset, read from DVC's lock file.

    Two runs with the same data_version were trained on exactly the same images and labels.
    """
    lock_path = Path(lock_path)
    if not lock_path.exists():
        return "unknown"
    lock = yaml.safe_load(lock_path.read_text(encoding="utf-8"))
    outs = lock.get("stages", {}).get("prepare", {}).get("outs", [])
    hashes = sorted(f"{o['path']}:{o['md5']}" for o in outs)
    if not hashes:
        return "unknown"
    return hashlib.md5("|".join(hashes).encode()).hexdigest()[:12]


def log_epoch_metrics(trainer) -> None:
    """Ultralytics callback, called after each epoch's validation: send losses + mAP to MLflow."""
    metrics = {**trainer.label_loss_items(trainer.tloss, prefix="train"), **trainer.metrics}
    mlflow.log_metrics({mlflow_safe(k): float(v) for k, v in metrics.items()}, step=trainer.epoch)


def main() -> None:
    parser = argparse.ArgumentParser(description="Train YOLO and log to MLflow.")
    parser.add_argument("--config", default="configs/train.yaml")
    parser.add_argument("--run-name", default=None, help="name shown in MLflow (default: config name)")
    args = parser.parse_args()

    config = load_config(args.config)  # fails fast on a bad config
    if not Path(config.data).exists():
        raise SystemExit(f"{config.data} not found: run `dvc repro` first to build the dataset.")

    # We log to MLflow ourselves (one explicit run), so Ultralytics' automatic logger is turned off.
    settings.update({"mlflow": False})
    setup_mlflow()
    run_name = args.run_name or Path(args.config).stem

    with mlflow.start_run(run_name=run_name) as run:
        # --- What this run is made of: config + data version + code version ---
        mlflow.log_params(config.to_mlflow_params())
        mlflow.set_tags({"git_commit": git_commit(), "data_version": data_version()})
        mlflow.log_artifact(args.config, artifact_path="config")
        stats = Path(config.data).parent / "stats.json"
        if stats.exists():
            mlflow.log_artifact(str(stats), artifact_path="data")

        # --- Training, with per-epoch logging ---
        model = YOLO(config.model)
        model.add_callback("on_fit_epoch_end", log_epoch_metrics)
        model.train(**config.to_yolo_kwargs(), project=str(RUNS_DIR.resolve()),
                    name=run.info.run_id, exist_ok=True)

        # --- Final evaluation of the BEST epoch on the validation set ---
        save_dir = RUNS_DIR / run.info.run_id
        best_weights = save_dir / "weights" / "best.pt"
        best = YOLO(str(best_weights))
        val = best.val(data=config.data, imgsz=config.imgsz, project=str(RUNS_DIR.resolve()),
                       name=f"{run.info.run_id}_val", exist_ok=True, verbose=False)

        final = {"final/mAP50": val.box.map50, "final/mAP50-95": val.box.map,
                 "final/precision": val.box.mp, "final/recall": val.box.mr}
        for i, cls_id in enumerate(val.box.ap_class_index):
            final[f"final/AP50/{best.names[int(cls_id)]}"] = val.box.ap50[i]
        mlflow.log_metrics({k: float(v) for k, v in final.items()})

        # --- Artifacts: the model + the plots you will put in your report ---
        mlflow.log_artifact(str(best_weights), artifact_path="weights")
        for plot in ["results.png", "results.csv", "confusion_matrix_normalized.png"]:
            if (save_dir / plot).exists():
                mlflow.log_artifact(str(save_dir / plot), artifact_path="plots")

        print(f"\nRun {run.info.run_id} done: mAP50 = {val.box.map50:.3f}, "
              f"mAP50-95 = {val.box.map:.3f}")
        print(f"Best weights: {best_weights}")


if __name__ == "__main__":
    main()
