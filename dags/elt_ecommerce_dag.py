from datetime import datetime

from airflow.sdk import DAG
from airflow.providers.standard.operators.bash import BashOperator

DBT_DIR = "/opt/airflow/ecommerce_dbt"

with DAG(
    dag_id="ecommerce_load_raw",
    start_date=datetime(2025, 3, 10),
    schedule=None,
    catchup=False,
    max_active_runs=1,
) as dag:
    charger_raw = BashOperator(
        task_id="charger_raw",
        bash_command="cd /opt/airflow && python /opt/airflow/extract_load.py",
    )

    dbt_seed = BashOperator(
        task_id="dbt_seed",
        bash_command=f"dbt seed --project-dir {DBT_DIR} --profiles-dir {DBT_DIR}",
    )

    dbt_run_staging = BashOperator(
        task_id="dbt_run_staging",
        bash_command=(
            f"dbt run --select path:models/staging "
            f"--project-dir {DBT_DIR} --profiles-dir {DBT_DIR}"
        ),
    )

    dbt_run_intermediate = BashOperator(
        task_id="dbt_run_intermediate",
        bash_command=(
            f"dbt run --select path:models/intermediate "
            f"--project-dir {DBT_DIR} --profiles-dir {DBT_DIR}"
        ),
    )

    dbt_run_marts = BashOperator(
        task_id="dbt_run_marts",
        bash_command=(
            f"dbt run --select path:models/marts "
            f"--project-dir {DBT_DIR} --profiles-dir {DBT_DIR}"
        ),
    )

    charger_raw >> dbt_seed >> dbt_run_staging >> dbt_run_intermediate >> dbt_run_marts