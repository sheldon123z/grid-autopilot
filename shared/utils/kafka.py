"""
Kafka utilities for Grid AutoPilot.

Provides async Kafka producer and consumer wrappers with support for
Avro/JSON serialization and schema registry integration.
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from typing import Any, Callable, Dict, Generic, List, Optional, TypeVar

logger = logging.getLogger(__name__)

T = TypeVar("T")


class SerializationType(Enum):
    """Supported serialization types."""

    JSON = "json"
    AVRO = "avro"


@dataclass
class KafkaConfig:
    """Kafka connection configuration."""

    bootstrap_servers: str = "localhost:9092"
    schema_registry_url: Optional[str] = None
    security_protocol: str = "PLAINTEXT"
    sasl_mechanism: Optional[str] = None
    sasl_username: Optional[str] = None
    sasl_password: Optional[str] = None
    ssl_cafile: Optional[str] = None
    ssl_certfile: Optional[str] = None
    ssl_keyfile: Optional[str] = None
    client_id: Optional[str] = None
    request_timeout_ms: int = 30000
    metadata_max_age_ms: int = 300000


@dataclass
class ProducerConfig:
    """Kafka producer specific configuration."""

    acks: str = "all"
    retries: int = 3
    retry_backoff_ms: int = 100
    max_in_flight_requests_per_connection: int = 5
    compression_type: str = "gzip"
    batch_size: int = 16384
    linger_ms: int = 5
    buffer_memory: int = 33554432
    max_request_size: int = 1048576


@dataclass
class ConsumerConfig:
    """Kafka consumer specific configuration."""

    group_id: str = "default-group"
    auto_offset_reset: str = "earliest"
    enable_auto_commit: bool = False
    auto_commit_interval_ms: int = 5000
    max_poll_records: int = 500
    max_poll_interval_ms: int = 300000
    session_timeout_ms: int = 10000
    heartbeat_interval_ms: int = 3000
    fetch_min_bytes: int = 1
    fetch_max_wait_ms: int = 500


class MessageSerializer(ABC, Generic[T]):
    """Abstract base class for message serialization."""

    @abstractmethod
    def serialize(self, value: T) -> bytes:
        """Serialize a value to bytes."""
        pass

    @abstractmethod
    def deserialize(self, data: bytes) -> T:
        """Deserialize bytes to a value."""
        pass


class JsonSerializer(MessageSerializer[Dict[str, Any]]):
    """JSON message serializer."""

    def __init__(self, encoding: str = "utf-8"):
        self.encoding = encoding

    def serialize(self, value: Dict[str, Any]) -> bytes:
        """Serialize a dictionary to JSON bytes."""
        return json.dumps(value, ensure_ascii=False, default=str).encode(self.encoding)

    def deserialize(self, data: bytes) -> Dict[str, Any]:
        """Deserialize JSON bytes to a dictionary."""
        return json.loads(data.decode(self.encoding))


class AvroSerializer(MessageSerializer[Dict[str, Any]]):
    """
    Avro message serializer with Schema Registry support.

    Requires confluent-kafka[avro] package.
    """

    def __init__(
        self,
        schema_registry_url: str,
        schema_str: Optional[str] = None,
        subject_name: Optional[str] = None,
    ):
        self.schema_registry_url = schema_registry_url
        self.schema_str = schema_str
        self.subject_name = subject_name
        self._serializer = None
        self._deserializer = None
        self._initialized = False

    def _init_serializer(self) -> None:
        """Lazy initialization of Avro serializer."""
        if self._initialized:
            return

        try:
            from confluent_kafka.schema_registry import SchemaRegistryClient
            from confluent_kafka.schema_registry.avro import (
                AvroDeserializer,
                AvroSerializer as ConfluentAvroSerializer,
            )

            schema_registry_conf = {"url": self.schema_registry_url}
            schema_registry_client = SchemaRegistryClient(schema_registry_conf)

            if self.schema_str:
                self._serializer = ConfluentAvroSerializer(schema_registry_client, self.schema_str)
            self._deserializer = AvroDeserializer(schema_registry_client)
            self._initialized = True

        except ImportError as e:
            raise ImportError(
                "Avro serialization requires confluent-kafka[avro]. "
                "Install with: pip install confluent-kafka[avro]"
            ) from e

    def serialize(self, value: Dict[str, Any]) -> bytes:
        """Serialize a dictionary to Avro bytes."""
        self._init_serializer()
        if self._serializer is None:
            raise ValueError("Avro serializer not initialized. Provide schema_str.")
        # Note: confluent_kafka serializer returns bytes directly
        return self._serializer(value, None)

    def deserialize(self, data: bytes) -> Dict[str, Any]:
        """Deserialize Avro bytes to a dictionary."""
        self._init_serializer()
        return self._deserializer(data, None)


@dataclass
class KafkaMessage(Generic[T]):
    """Represents a Kafka message."""

    topic: str
    value: T
    key: Optional[bytes] = None
    headers: Optional[Dict[str, str]] = None
    partition: Optional[int] = None
    offset: Optional[int] = None
    timestamp: Optional[int] = None
    error: Optional[str] = None


class AsyncKafkaProducer:
    """
    Async Kafka producer wrapper.

    Provides async message production with support for various serialization formats.

    Usage:
        config = KafkaConfig(bootstrap_servers="localhost:9092")
        producer_config = ProducerConfig()

        async with AsyncKafkaProducer(config, producer_config) as producer:
            await producer.send("my-topic", {"key": "value"})
    """

    def __init__(
        self,
        kafka_config: KafkaConfig,
        producer_config: Optional[ProducerConfig] = None,
        serializer: Optional[MessageSerializer] = None,
        key_serializer: Optional[Callable[[Any], bytes]] = None,
    ):
        self.kafka_config = kafka_config
        self.producer_config = producer_config or ProducerConfig()
        self.serializer = serializer or JsonSerializer()
        self.key_serializer = key_serializer or (lambda k: str(k).encode("utf-8") if k else None)
        self._producer = None
        self._loop = None
        self._started = False

    async def start(self) -> None:
        """Start the producer."""
        if self._started:
            return

        try:
            from aiokafka import AIOKafkaProducer

            self._loop = asyncio.get_event_loop()
            self._producer = AIOKafkaProducer(
                bootstrap_servers=self.kafka_config.bootstrap_servers,
                client_id=self.kafka_config.client_id,
                acks=self.producer_config.acks,
                compression_type=self.producer_config.compression_type,
                max_batch_size=self.producer_config.batch_size,
                linger_ms=self.producer_config.linger_ms,
                request_timeout_ms=self.kafka_config.request_timeout_ms,
                retry_backoff_ms=self.producer_config.retry_backoff_ms,
                max_request_size=self.producer_config.max_request_size,
            )
            await self._producer.start()
            self._started = True
            logger.info(
                "Kafka producer started",
                extra={"bootstrap_servers": self.kafka_config.bootstrap_servers},
            )

        except ImportError as e:
            raise ImportError(
                "AsyncKafkaProducer requires aiokafka. Install with: pip install aiokafka"
            ) from e

    async def stop(self) -> None:
        """Stop the producer."""
        if self._producer and self._started:
            await self._producer.stop()
            self._started = False
            logger.info("Kafka producer stopped")

    async def __aenter__(self) -> "AsyncKafkaProducer":
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.stop()

    async def send(
        self,
        topic: str,
        value: Any,
        key: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
        partition: Optional[int] = None,
    ) -> KafkaMessage:
        """
        Send a message to a Kafka topic.

        Args:
            topic: Target topic name
            value: Message value (will be serialized)
            key: Optional message key
            headers: Optional message headers
            partition: Optional target partition

        Returns:
            KafkaMessage with send result metadata
        """
        if not self._started:
            raise RuntimeError("Producer not started. Call start() first or use async context.")

        try:
            serialized_value = self.serializer.serialize(value)
            serialized_key = self.key_serializer(key) if key else None

            kafka_headers = (
                [(k, v.encode("utf-8")) for k, v in headers.items()] if headers else None
            )

            result = await self._producer.send_and_wait(
                topic,
                value=serialized_value,
                key=serialized_key,
                headers=kafka_headers,
                partition=partition,
            )

            return KafkaMessage(
                topic=topic,
                value=value,
                key=serialized_key,
                headers=headers,
                partition=result.partition,
                offset=result.offset,
                timestamp=result.timestamp,
            )

        except Exception as e:
            logger.error(f"Failed to send message to {topic}: {e}")
            return KafkaMessage(
                topic=topic,
                value=value,
                key=self.key_serializer(key) if key else None,
                headers=headers,
                error=str(e),
            )

    async def send_batch(
        self,
        topic: str,
        messages: List[Dict[str, Any]],
        key_field: Optional[str] = None,
    ) -> List[KafkaMessage]:
        """
        Send multiple messages to a topic.

        Args:
            topic: Target topic name
            messages: List of message values
            key_field: Optional field name to use as message key

        Returns:
            List of KafkaMessage results
        """
        results = []
        for msg in messages:
            key = msg.get(key_field) if key_field else None
            result = await self.send(topic, msg, key=key)
            results.append(result)
        return results


class AsyncKafkaConsumer:
    """
    Async Kafka consumer wrapper.

    Provides async message consumption with support for various serialization formats.

    Usage:
        config = KafkaConfig(bootstrap_servers="localhost:9092")
        consumer_config = ConsumerConfig(group_id="my-group")

        async with AsyncKafkaConsumer(config, consumer_config, ["my-topic"]) as consumer:
            async for message in consumer:
                print(message.value)
    """

    def __init__(
        self,
        kafka_config: KafkaConfig,
        consumer_config: ConsumerConfig,
        topics: List[str],
        deserializer: Optional[MessageSerializer] = None,
    ):
        self.kafka_config = kafka_config
        self.consumer_config = consumer_config
        self.topics = topics
        self.deserializer = deserializer or JsonSerializer()
        self._consumer = None
        self._started = False

    async def start(self) -> None:
        """Start the consumer."""
        if self._started:
            return

        try:
            from aiokafka import AIOKafkaConsumer

            self._consumer = AIOKafkaConsumer(
                *self.topics,
                bootstrap_servers=self.kafka_config.bootstrap_servers,
                client_id=self.kafka_config.client_id,
                group_id=self.consumer_config.group_id,
                auto_offset_reset=self.consumer_config.auto_offset_reset,
                enable_auto_commit=self.consumer_config.enable_auto_commit,
                auto_commit_interval_ms=self.consumer_config.auto_commit_interval_ms,
                max_poll_records=self.consumer_config.max_poll_records,
                max_poll_interval_ms=self.consumer_config.max_poll_interval_ms,
                session_timeout_ms=self.consumer_config.session_timeout_ms,
                heartbeat_interval_ms=self.consumer_config.heartbeat_interval_ms,
                fetch_min_bytes=self.consumer_config.fetch_min_bytes,
                fetch_max_wait_ms=self.consumer_config.fetch_max_wait_ms,
            )
            await self._consumer.start()
            self._started = True
            logger.info(
                "Kafka consumer started",
                extra={
                    "topics": self.topics,
                    "group_id": self.consumer_config.group_id,
                },
            )

        except ImportError as e:
            raise ImportError(
                "AsyncKafkaConsumer requires aiokafka. Install with: pip install aiokafka"
            ) from e

    async def stop(self) -> None:
        """Stop the consumer."""
        if self._consumer and self._started:
            await self._consumer.stop()
            self._started = False
            logger.info("Kafka consumer stopped")

    async def __aenter__(self) -> "AsyncKafkaConsumer":
        """Async context manager entry."""
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Async context manager exit."""
        await self.stop()

    def __aiter__(self) -> "AsyncKafkaConsumer":
        """Async iterator protocol."""
        return self

    async def __anext__(self) -> KafkaMessage:
        """Get next message."""
        if not self._started:
            raise RuntimeError("Consumer not started. Call start() first or use async context.")

        try:
            msg = await self._consumer.__anext__()
            return self._process_message(msg)
        except StopAsyncIteration:
            raise

    def _process_message(self, msg) -> KafkaMessage:
        """Process a raw Kafka message."""
        try:
            value = self.deserializer.deserialize(msg.value) if msg.value else None
            headers = {k: v.decode("utf-8") for k, v in msg.headers} if msg.headers else None

            return KafkaMessage(
                topic=msg.topic,
                value=value,
                key=msg.key,
                headers=headers,
                partition=msg.partition,
                offset=msg.offset,
                timestamp=msg.timestamp,
            )

        except Exception as e:
            logger.error(f"Failed to deserialize message: {e}")
            return KafkaMessage(
                topic=msg.topic,
                value=msg.value,
                key=msg.key,
                partition=msg.partition,
                offset=msg.offset,
                timestamp=msg.timestamp,
                error=f"Deserialization error: {e}",
            )

    async def commit(self) -> None:
        """Commit current offsets."""
        if self._consumer and self._started:
            await self._consumer.commit()

    async def seek_to_beginning(self) -> None:
        """Seek to the beginning of all partitions."""
        if self._consumer and self._started:
            await self._consumer.seek_to_beginning()

    async def seek_to_end(self) -> None:
        """Seek to the end of all partitions."""
        if self._consumer and self._started:
            await self._consumer.seek_to_end()

    async def consume_batch(
        self,
        timeout_ms: int = 1000,
        max_records: Optional[int] = None,
    ) -> List[KafkaMessage]:
        """
        Consume a batch of messages.

        Args:
            timeout_ms: Maximum time to wait for messages
            max_records: Maximum number of records to return

        Returns:
            List of KafkaMessage objects
        """
        if not self._started:
            raise RuntimeError("Consumer not started. Call start() first or use async context.")

        messages = []
        max_records = max_records or self.consumer_config.max_poll_records

        try:
            data = await self._consumer.getmany(
                timeout_ms=timeout_ms,
                max_records=max_records,
            )

            for tp, records in data.items():
                for record in records:
                    messages.append(self._process_message(record))

        except Exception as e:
            logger.error(f"Failed to consume batch: {e}")

        return messages


def create_topic_name(service: str, event_type: str, prefix: str = "gmcp") -> str:
    """
    Create a standardized Kafka topic name.

    Args:
        service: Service name (e.g., "data", "topology")
        event_type: Event type (e.g., "scada_raw", "updates")
        prefix: Topic prefix (default: "gmcp")

    Returns:
        Formatted topic name (e.g., "gmcp.data.scada_raw")
    """
    return f"{prefix}.{service}.{event_type}"


# Topic name constants following spec
class Topics:
    """Standard Kafka topic names for all platforms."""

    # ==========================================================================
    # GMCP (Grid Multi-modal Cognition Platform) Topics
    # ==========================================================================

    # Data ingestion topics
    DATA_SCADA_RAW = "gmcp.data.scada_raw"
    DATA_PMU_RAW = "gmcp.data.pmu_raw"
    DATA_LEDGER_CHANGES = "gmcp.data.ledger_changes"

    # Feature topics
    FEATURE_TIME_SERIES = "gmcp.feature.time_series"
    FEATURE_VISION = "gmcp.feature.vision"
    FEATURE_TEXT = "gmcp.feature.text"

    # Topology topics
    TOPOLOGY_UPDATES = "gmcp.topology.updates"

    # Consistency topics
    CONSISTENCY_ANOMALIES = "gmcp.consistency.anomalies"

    # Knowledge topics
    KNOWLEDGE_UPDATES = "gmcp.knowledge.updates"

    # Digital twin topics
    DIGITAL_TWIN_STATE = "gmcp.digital_twin.state"
    DIGITAL_TWIN_SIMULATION = "gmcp.digital_twin.simulation"

    # ==========================================================================
    # ISDP (Intelligent Scheduling Decision Platform) Topics
    # ==========================================================================

    # LLM engine topics
    LLM_REQUEST = "isdp.llm.request"
    LLM_RESPONSE = "isdp.llm.response"

    # Scheduling topics
    SCHEDULING_PLAN_CREATED = "isdp.scheduling.plan_created"
    SCHEDULING_PLAN_UPDATED = "isdp.scheduling.plan_updated"

    # Task graph topics
    TASK_GRAPH_UPDATED = "isdp.task_graph.updated"

    # Autopilot topics
    AUTOPILOT_ACTION = "isdp.autopilot.action"
    AUTOPILOT_STATUS = "isdp.autopilot.status"

    # Human-AI collaboration topics
    HUMAN_AI_FEEDBACK = "isdp.human_ai.feedback"
    HUMAN_AI_APPROVAL = "isdp.human_ai.approval"
    HUMAN_AI_ESCALATION = "isdp.human_ai.escalation"

    # ==========================================================================
    # FCDS (Fault Collaborative Decision System) Topics
    # ==========================================================================

    # Alarm topics
    ALARM_RAW = "fcds.alarm.raw"
    ALARM_FUSED = "fcds.alarm.fused"

    # Situation awareness topics
    SITUATION_UPDATE = "fcds.situation.update"
    SITUATION_RISK_LEVEL = "fcds.situation.risk_level"

    # Diagnosis topics
    DIAGNOSIS_RESULT = "fcds.diagnosis.result"
    DIAGNOSIS_FEEDBACK = "fcds.diagnosis.feedback"

    # Decision topics
    DECISION_PROPOSAL = "fcds.decision.proposal"
    DECISION_APPROVED = "fcds.decision.approved"

    # Execution topics
    EXECUTION_STARTED = "fcds.execution.started"
    EXECUTION_PROGRESS = "fcds.execution.progress"
    EXECUTION_COMPLETED = "fcds.execution.completed"
    EXECUTION_ROLLBACK = "fcds.execution.rollback"

    # ==========================================================================
    # Cross-platform event topics
    # ==========================================================================

    # Service lifecycle events
    SERVICE_STARTED = "system.service.started"
    SERVICE_STOPPED = "system.service.stopped"
    SERVICE_HEALTH_CHANGED = "system.service.health_changed"

    @classmethod
    def all_topics(cls) -> list[str]:
        """Return all defined topic names."""
        return [
            v for k, v in vars(cls).items()
            if isinstance(v, str) and not k.startswith("_")
        ]


@dataclass
class CrossServiceEvent:
    """Standard cross-service event envelope.

    Used for Kafka messages that flow between different platforms
    (GMCP -> ISDP -> FCDS).
    """

    event_type: str
    source_service: str
    payload: Dict[str, Any]
    correlation_id: Optional[str] = None
    timestamp: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for Kafka production."""
        from datetime import datetime, timezone

        return {
            "event_type": self.event_type,
            "source_service": self.source_service,
            "payload": self.payload,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp or datetime.now(timezone.utc).isoformat(),
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CrossServiceEvent":
        """Deserialize from dictionary."""
        return cls(
            event_type=data["event_type"],
            source_service=data["source_service"],
            payload=data.get("payload", {}),
            correlation_id=data.get("correlation_id"),
            timestamp=data.get("timestamp"),
            metadata=data.get("metadata"),
        )
