# 공식 apache/spark 이미지는 Python 3.10 이라 팀 기준(3.12)과 달라 직접 만든다.
# 드라이버와 워커의 Python 버전이 다르면 PySpark 작업이 실패한다.
FROM python:3.12-slim

# Delta 4.5.0 은 Spark 4.1~4.3 을, Great Expectations 1.25 는 4.2 미만을 지원한다.
# 셋이 함께 맞는 4.1 계열을 쓴다. 바꿀 때는 아래 네 값을 같이 바꾼다.
ARG SPARK_VERSION=4.1.4
ARG SPARK_LINE=4.1
ARG SCALA_LINE=2.13
ARG DELTA_VERSION=4.5.0

RUN apt-get update \
  && apt-get install -y --no-install-recommends openjdk-21-jre-headless procps tini \
  && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "pyspark==${SPARK_VERSION}" "delta-spark==${DELTA_VERSION}"

ENV SPARK_HOME=/usr/local/lib/python3.12/site-packages/pyspark \
    PYSPARK_PYTHON=/usr/local/bin/python3 \
    SPARK_NO_DAEMONIZE=true

# 실행할 때 인터넷이 없어도 되도록 Delta 와 Kafka 커넥터를 이미지에 넣는다.
COPY add_connectors.py /tmp/add_connectors.py
RUN printf 'from pyspark.sql import SparkSession\nSparkSession.builder.getOrCreate().stop()\n' > /tmp/noop.py \
  && "${SPARK_HOME}/bin/spark-submit" --master 'local[1]' \
       --conf spark.jars.ivy=/tmp/ivy \
       --packages "io.delta:delta-spark_${SPARK_LINE}_${SCALA_LINE}:${DELTA_VERSION},org.apache.spark:spark-sql-kafka-0-10_${SCALA_LINE}:${SPARK_VERSION}" \
       /tmp/noop.py \
  && python /tmp/add_connectors.py /tmp/ivy/jars "${SPARK_HOME}/jars" \
  && rm -rf /tmp/ivy /tmp/noop.py /tmp/add_connectors.py

COPY spark-defaults.conf ${SPARK_HOME}/conf/spark-defaults.conf

RUN useradd --uid 1000 --create-home spark \
  && mkdir -p /data/lake /opt/spark-work \
  && chown -R spark:spark /data/lake /opt/spark-work
USER spark
WORKDIR /home/spark

ENTRYPOINT ["/usr/bin/tini", "--"]
