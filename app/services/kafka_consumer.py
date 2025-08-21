import asyncio
import json
import logging
import os
from typing import Dict, Any
from aiokafka import AIOKafkaConsumer
from aiokafka.errors import KafkaError

from utils.transformers import transform_vehicle_positions_from_kafka, transform_trip_updates_from_kafka
from core.cache import redis_pool
from core.config import get_settings
from .consumer import BaseConsumerService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

class KafkaConsumerService(BaseConsumerService):
    def __init__(self):
        super().__init__()
        self.consumer = None
        self.topics = ['vehicle_positions', 'trip_updates']

    async def start(self):
        try:
            self.consumer = AIOKafkaConsumer(
                *self.topics,
                bootstrap_servers=settings.kafka_bootstrap_servers,
                group_id="fastapi-consumer-group",
                auto_offset_reset="latest",
                value_deserializer=lambda m: json.loads(m.decode('utf-8'))
            )

            await self.consumer.start()
            self.running = True
            logger.info(f"Kafka consumer started, subscribed to: {self.topics}")

            async for message in self.consumer:
                if not self.running:
                    break

                try:
                    await self.process_message(message)
                except Exception as e:
                    logger.error(f"Error processing message: {e}")

        except Exception as e:
            logger.error(f"Error starting consumer: {e}")
            self.running = False
        finally:
            await self.stop()

    async def process_message(self, message):
        try:
            topic = message.topic
            data = message.value

            if topic == 'vehicle_positions':
                processed_data = transform_vehicle_positions_from_kafka(data)
            elif topic == 'trip_updates':
                processed_data = transform_trip_updates_from_kafka(data)
            else:
                return

            if redis_pool:
                await redis_pool.set(f"latest_{topic}", json.dumps(processed_data), ex=300)

            broadcast_message = {
                'type': topic,
                'data': processed_data,
                'timestamp': asyncio.get_event_loop().time() * 1000
            }

            await self.broadcast_message(broadcast_message)

        except Exception as e:
            logger.error(f"Error processing message from topic {message.topic}: {e}")

    async def get_latest_data(self, data_type: str) -> Dict[str, Any]:
        try:
            cached_data = await redis_pool.get(f"latest_{data_type}")
            if cached_data:
                return json.loads(cached_data)
            return {"type": data_type, "data": []}
        except Exception as e:
            logger.error(f"Error retrieving cached {data_type}: {e}")
            return {"type": data_type, "data": []}

    async def stop(self):
        self.running = False
        if self.consumer:
            await self.consumer.stop()
            logger.info("Kafka consumer stopped")
