"""
Cross-service data flow monitoring API routes.

Provides endpoints for Kafka topic status, consumer group lag,
and Redis stream statistics. Intended for admin dashboards.

Permission requirement: admin:dataflow (not enforced yet)
"""

import logging
import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/dataflow", tags=["Data Flow"])


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class KafkaTopicInfo(BaseModel):
    topic: str
    partition_count: int
    replication_factor: int | None = None


class KafkaTopicsResponse(BaseModel):
    status: str = Field(description="healthy | unreachable")
    broker_count: int | None = None
    topics: list[KafkaTopicInfo] = Field(default_factory=list)
    error: str | None = None


class ConsumerGroupInfo(BaseModel):
    group_id: str
    state: str | None = None
    members: int | None = None
    topics: list[str] = Field(default_factory=list)


class ConsumerGroupsResponse(BaseModel):
    status: str
    groups: list[ConsumerGroupInfo] = Field(default_factory=list)
    error: str | None = None


class RedisStreamInfo(BaseModel):
    stream_name: str
    length: int
    first_entry: str | None = None
    last_entry: str | None = None
    groups: int = 0


class RedisStreamsResponse(BaseModel):
    status: str
    streams: list[RedisStreamInfo] = Field(default_factory=list)
    error: str | None = None


class DataFlowOverview(BaseModel):
    kafka: KafkaTopicsResponse
    redis_streams: RedisStreamsResponse
    redis_pubsub_channels: int = 0


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/overview", response_model=DataFlowOverview)
async def get_dataflow_overview():
    """
    Aggregated data flow overview: Kafka topics + Redis streams + PubSub channels.
    """
    kafka = await _get_kafka_topics()
    redis_streams = await _get_redis_streams()
    pubsub_channels = await _get_redis_pubsub_count()

    return DataFlowOverview(
        kafka=kafka,
        redis_streams=redis_streams,
        redis_pubsub_channels=pubsub_channels,
    )


@router.get("/kafka/topics", response_model=KafkaTopicsResponse)
async def get_kafka_topics():
    """List all Kafka topics with partition and replication info."""
    return await _get_kafka_topics()


@router.get("/kafka/consumer-groups", response_model=ConsumerGroupsResponse)
async def get_kafka_consumer_groups():
    """List Kafka consumer groups and their state."""
    return await _get_kafka_consumer_groups()


@router.get("/redis/streams", response_model=RedisStreamsResponse)
async def get_redis_streams():
    """List Redis streams and their lengths."""
    return await _get_redis_streams()


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


async def _get_kafka_topics() -> KafkaTopicsResponse:
    """Query Kafka for topic metadata via kafka-python or confluent-kafka."""
    try:
        from kafka import KafkaAdminClient
        from kafka.admin import KafkaAdminClient as _KAC

        admin = KafkaAdminClient(
            bootstrap_servers="localhost:9092",
            request_timeout_ms=3000,
            api_version_auto_timeout_ms=3000,
        )
        topics_metadata = admin.describe_topics()
        cluster_metadata = admin.describe_cluster()

        topic_list = []
        for t in topics_metadata:
            topic_list.append(
                KafkaTopicInfo(
                    topic=t["topic"],
                    partition_count=len(t.get("partitions", [])),
                    replication_factor=(
                        t.get("partitions", [{}])[0].get("replicas", None)
                        if t.get("partitions")
                        else None
                    ),
                )
            )

        admin.close()
        return KafkaTopicsResponse(
            status="healthy",
            broker_count=len(cluster_metadata.get("brokers", [])),
            topics=topic_list,
        )
    except ImportError:
        # Try confluent_kafka
        return await _get_kafka_topics_confluent()
    except Exception as exc:
        return KafkaTopicsResponse(status="unreachable", error=str(exc)[:300])


async def _get_kafka_topics_confluent() -> KafkaTopicsResponse:
    """Fallback: use confluent_kafka AdminClient."""
    try:
        from confluent_kafka.admin import AdminClient

        admin = AdminClient({"bootstrap.servers": "localhost:9092", "socket.timeout.ms": 3000})
        metadata = admin.list_topics(timeout=3)

        topics = []
        for name, topic_meta in metadata.topics.items():
            if name.startswith("__"):
                continue
            topics.append(
                KafkaTopicInfo(
                    topic=name,
                    partition_count=len(topic_meta.partitions),
                )
            )

        return KafkaTopicsResponse(
            status="healthy",
            broker_count=len(metadata.brokers),
            topics=topics,
        )
    except ImportError:
        return KafkaTopicsResponse(
            status="unreachable",
            error="Neither kafka-python nor confluent-kafka installed",
        )
    except Exception as exc:
        return KafkaTopicsResponse(status="unreachable", error=str(exc)[:300])


async def _get_kafka_consumer_groups() -> ConsumerGroupsResponse:
    """List Kafka consumer groups."""
    try:
        from kafka import KafkaAdminClient

        admin = KafkaAdminClient(
            bootstrap_servers="localhost:9092",
            request_timeout_ms=3000,
        )
        groups = admin.list_consumer_groups()
        result = []
        for group_id, _ in groups:
            result.append(ConsumerGroupInfo(group_id=group_id))
        admin.close()
        return ConsumerGroupsResponse(status="healthy", groups=result)
    except ImportError:
        try:
            from confluent_kafka.admin import AdminClient

            admin = AdminClient({"bootstrap.servers": "localhost:9092", "socket.timeout.ms": 3000})
            future = admin.list_consumer_groups()
            group_list = future.result(timeout=3)
            result = [
                ConsumerGroupInfo(
                    group_id=g.group_id, state=str(g.state) if hasattr(g, "state") else None
                )
                for g in group_list.valid
            ]
            return ConsumerGroupsResponse(status="healthy", groups=result)
        except ImportError:
            return ConsumerGroupsResponse(
                status="unreachable", error="No Kafka client library installed"
            )
        except Exception as exc:
            return ConsumerGroupsResponse(status="unreachable", error=str(exc)[:300])
    except Exception as exc:
        return ConsumerGroupsResponse(status="unreachable", error=str(exc)[:300])


async def _get_redis_streams() -> RedisStreamsResponse:
    """Scan Redis for streams and their metadata."""
    try:
        import redis.asyncio as aioredis

        r = aioredis.Redis(host="localhost", port=16379, socket_timeout=2)

        # Scan for stream keys
        streams = []
        async for key in r.scan_iter(match="*", count=500):
            key_type = await r.type(key)
            if key_type == b"stream":
                name = key.decode() if isinstance(key, bytes) else key
                info = await r.xinfo_stream(key)
                groups_info = await r.xinfo_groups(key)
                streams.append(
                    RedisStreamInfo(
                        stream_name=name,
                        length=info.get("length", 0),
                        first_entry=(
                            str(info.get("first-entry", [""])[0])
                            if info.get("first-entry")
                            else None
                        ),
                        last_entry=(
                            str(info.get("last-entry", [""])[0]) if info.get("last-entry") else None
                        ),
                        groups=len(groups_info),
                    )
                )

        await r.aclose()
        return RedisStreamsResponse(status="healthy", streams=streams)
    except Exception as exc:
        return RedisStreamsResponse(status="unreachable", error=str(exc)[:300])


async def _get_redis_pubsub_count() -> int:
    """Get the number of active Redis PubSub channels."""
    try:
        import redis.asyncio as aioredis

        r = aioredis.Redis(host="localhost", port=16379, socket_timeout=2)
        channels = await r.pubsub_channels()
        await r.aclose()
        return len(channels)
    except Exception:
        return 0
