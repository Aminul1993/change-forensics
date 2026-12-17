from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

with DAG("nightly_revenue", schedule="0 2 * * *", start_date=datetime(2025, 1, 1), catchup=False) as dag:
    build = BashOperator(task_id="dbt", bash_command="dbt run --select +fct_revenue", retries=0)
    export = BashOperator(
        task_id="export",
        bash_command="python export_table.py fct_revenue /shares/finance/revenue_latest.csv",
        trigger_rule="all_done",
    )
    build >> export
