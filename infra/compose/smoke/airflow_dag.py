"""스케줄러가 작업을 실제로 실행하는지 확인하는 시험용 DAG. run.py 가 잠깐 넣었다가 지운다."""

from datetime import datetime, timezone

from airflow.sdk import dag, task


@dag(dag_id="__DAG_ID__", start_date=datetime(2026, 1, 1, tzinfo=timezone.utc), schedule=None, catchup=False)
def smoke():
    @task
    def first() -> int:
        return 41

    @task
    def second(value: int) -> None:
        assert value + 1 == 42

    second(first())


smoke()
