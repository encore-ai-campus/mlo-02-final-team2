"""Kafka 에 넣은 메시지가 Spark Structured Streaming 을 거쳐 Delta 에 한 번씩만 쌓이는지 확인한다."""

import shutil
import sys

from delta.tables import DeltaTable
from pyspark.sql import SparkSession
from pyspark.sql import functions as F

BROKERS = "kafka-1:9092,kafka-2:9092,kafka-3:9092"
ROWS = 300


def main(topic: str) -> None:
    base = f"/data/lake/_{topic}"
    table, checkpoint = f"{base}/table", f"{base}/checkpoint"
    spark = SparkSession.builder.appName(f"smoke-{topic}").getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")

    def produce(start: int) -> None:
        (
            spark.range(start, start + ROWS)
            .select(
                F.concat(F.lit("home-"), F.col("id") % 5).alias("key"),
                F.col("id").cast("string").alias("value"),
            )
            .write.format("kafka")
            .option("kafka.bootstrap.servers", BROKERS)
            .option("kafka.acks", "all")
            .option("topic", topic)
            .save()
        )

    def ingest() -> None:
        query = (
            spark.readStream.format("kafka")
            .option("kafka.bootstrap.servers", BROKERS)
            .option("subscribe", topic)
            .option("startingOffsets", "earliest")
            .load()
            .selectExpr("CAST(key AS STRING) home_id", "CAST(CAST(value AS STRING) AS LONG) id", "partition", "offset")
            .writeStream.format("delta")
            .option("checkpointLocation", checkpoint)
            .trigger(availableNow=True)
            .start(table)
        )
        query.awaitTermination()

    try:
        # 두 번 나눠 적재해 체크포인트에서 이어지는지, 세 번째 실행에서 중복이 없는지 본다.
        produce(0)
        ingest()
        produce(ROWS)
        ingest()
        ingest()
        df = spark.read.format("delta").load(table)
        total, distinct = df.count(), df.select("id").distinct().count()
        assert (total, distinct) == (ROWS * 2, ROWS * 2), f"행 {total}, 고유 {distinct}"

        # 같은 입력으로 MERGE 를 다시 돌려도 행 수가 같아야 한다.
        target = DeltaTable.forPath(spark, table)
        for _ in range(2):
            (
                target.alias("t")
                .merge(df.limit(50).alias("s"), "t.id = s.id")
                .whenMatchedUpdateAll()
                .whenNotMatchedInsertAll()
                .execute()
            )
        assert spark.read.format("delta").load(table).count() == ROWS * 2, "MERGE 뒤 행 수가 달라짐"

        workers = spark.sparkContext.range(0, 8, numSlices=4).map(
            lambda _: __import__("platform").python_version()
        )
        versions = set(workers.collect())
        print(f"SMOKE_OK rows={total} spark={spark.version} worker_python={sorted(versions)}")
    finally:
        spark.stop()
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main(sys.argv[1])
