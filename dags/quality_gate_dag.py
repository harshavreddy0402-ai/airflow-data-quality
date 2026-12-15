"""Airflow 2.x DAG. Ensure the project folder is available on every worker."""
from datetime import datetime,timezone
from pathlib import Path
import os
import sys
from airflow.decorators import dag,task
from airflow.exceptions import AirflowFailException
from airflow.operators.python import get_current_context

project=Path(os.environ.get("QUALITY_PROJECT_DIR",str(Path(__file__).resolve().parents[1])))
sys.path.insert(0,str(project))
from quality import run_gate

@dag(schedule="@daily",start_date=datetime(2026,12,15,tzinfo=timezone.utc),
     catchup=False,max_active_runs=1,tags=["portfolio","data-quality"])
def quality_gate():
    @task(retries=2)
    def validate_publish():
        ctx=get_current_context()
        source=Path(os.environ["QUALITY_INPUT_CSV"])
        target=Path(os.environ["QUALITY_OUTPUT_DIR"])
        report=run_gate(source,target,ctx["data_interval_end"])
        if not report["passed"]:
            raise AirflowFailException("; ".join(report["errors"]))
        return {"rows":report["rows"],"source_hash":report["source_hash"]}
    validate_publish()

quality_gate()
