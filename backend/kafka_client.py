"""Kafka client for message queueing."""

import json
import os
from pathlib import Path

from aiokafka import AIOKafkaProducer

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "localhost:9092")
USE_KAFKA = os.getenv("USE_KAFKA", "false").lower() == "true"

DEV_QUEUE_FILE = Path(__file__).parent / "dev_queue.jsonl"

_kafka_producer: AIOKafkaProducer | None = None


async def get_kafka_producer() -> AIOKafkaProducer | None:
    """Get or create Kafka producer (lazy initialization)."""
    global _kafka_producer
    if _kafka_producer is None:
        _kafka_producer = AIOKafkaProducer(bootstrap_servers=KAFKA_BROKER)
        await _kafka_producer.start()
    return _kafka_producer


async def publish_message(topic: str, data: dict) -> None:
    """Publish message to Kafka topic or dev mode queue."""
    if not USE_KAFKA:
        with open(DEV_QUEUE_FILE, "a") as f:
            f.write(json.dumps({"topic": topic, "data": data}) + "\n")
        print(f"[DEV MODE] Queued message to '{topic}': {data}")
    else:
        producer = await get_kafka_producer()
        await producer.send_and_wait(
            topic,
            value=json.dumps(data).encode("utf-8"),
        )
        print(f"[KAFKA] Published message to '{topic}'")


def get_queued_messages() -> list:
    """Return all queued messages and clear the queue (dev mode only)."""
    if not DEV_QUEUE_FILE.exists():
        return []

    messages = []
    with open(DEV_QUEUE_FILE, "r") as f:
        for line in f:
            line = line.strip()
            if line:
                messages.append(json.loads(line))

    # Clear the file after reading
    DEV_QUEUE_FILE.write_text("")

    return messages
