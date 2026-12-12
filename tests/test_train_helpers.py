"""Tests for the small helpers of the training script (no training, no GPU needed)."""

from tomato_agent.training.train import data_version, git_commit, mlflow_safe

LOCK = """
schema: '2.0'
stages:
  prepare:
    cmd: python -m tomato_agent.data.prepare_dataset
    outs:
    - path: data/processed/tomato/images
      md5: aaa.dir
    - path: data/processed/tomato/labels
      md5: bbb.dir
"""


def test_mlflow_safe_removes_parentheses():
    assert mlflow_safe("metrics/mAP50(B)") == "metrics/mAP50_B"
    assert mlflow_safe("train/box_loss") == "train/box_loss"


def test_data_version_is_stable(tmp_path):
    lock = tmp_path / "dvc.lock"
    lock.write_text(LOCK)
    assert data_version(lock) == data_version(lock)
    assert len(data_version(lock)) == 12


def test_data_version_changes_when_data_changes(tmp_path):
    lock = tmp_path / "dvc.lock"
    lock.write_text(LOCK)
    before = data_version(lock)
    lock.write_text(LOCK.replace("aaa.dir", "ccc.dir"))
    assert data_version(lock) != before


def test_data_version_without_lock_file(tmp_path):
    assert data_version(tmp_path / "missing.lock") == "unknown"


def test_git_commit_returns_something():
    assert git_commit()  # a hash, a hash-dirty, or "unknown" outside a git repo
