"""Connect MLflow to the tracking server configured in .env.

- Databricks (hosted): set DATABRICKS_HOST, DATABRICKS_TOKEN, MLFLOW_TRACKING_URI=databricks
  and MLFLOW_EXPERIMENT_NAME=/Users/<your-email>/tomato-yolo
- Nothing configured: falls back to a local SQLite file mlflow.db
  (view it with `mlflow ui --backend-store-uri sqlite:///mlflow.db`).

Connection test (from the project root):
    python -m tomato_agent.training.mlflow_setup
"""

import os

import mlflow
from dotenv import load_dotenv

DEFAULT_EXPERIMENT = "tomato-yolo"


def setup_mlflow() -> str:
    """Point MLflow at the right server and experiment. Returns the experiment name."""
    load_dotenv()  # reads .env from the current folder (project root)
    tracking_uri = os.getenv("MLFLOW_TRACKING_URI")
    if not tracking_uri:
        tracking_uri = "sqlite:///mlflow.db"
        print("MLFLOW_TRACKING_URI not set: logging locally to mlflow.db")
    mlflow.set_tracking_uri(tracking_uri)

    experiment = os.getenv("MLFLOW_EXPERIMENT_NAME", DEFAULT_EXPERIMENT)
    mlflow.set_experiment(experiment)  # creates it on first use
    return experiment


def main() -> None:
    """Log one tiny test run to prove the connection works."""
    experiment = setup_mlflow()
    with mlflow.start_run(run_name="connection-test") as run:
        mlflow.log_param("purpose", "connection test")
        mlflow.log_metric("hello", 1.0)
    print(f"OK: run {run.info.run_id} logged to experiment '{experiment}'")
    print(f"Tracking URI: {mlflow.get_tracking_uri()}")


if __name__ == "__main__":
    main()
