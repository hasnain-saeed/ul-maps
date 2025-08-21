import asyncio
import json
import logging
from typing import Dict, Any, Optional
from core.cache import redis_pool
from core.config import get_settings
from .consumer import BaseConsumerService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()

class RedisConsumerService(BaseConsumerService):
    def __init__(self):
        super().__init__()
        self.pubsub = None
        self.channels = ['vehicle_positions',]

    async def start(self):
        try:
            self.pubsub = redis_pool.pubsub()

            await self.pubsub.subscribe(*self.channels)
            self.running = True
            logger.info(f"Redis consumer started, subscribed to: {self.channels}")

            async for message in self.pubsub.listen():
                if not self.running:
                    break

                if message['type'] == 'message':
                    try:
                        await self.process_message(message)
                    except Exception as e:
                        logger.error(f"Error processing message: {e}")

        except Exception as e:
            logger.error(f"Error starting Redis consumer: {e}")
            self.running = False
        finally:
            await self.stop()

    async def process_message(self, message):
        try:
            channel = message['channel']
            data = json.loads(message['data'])

            await redis_pool.set(f"latest_{channel}", json.dumps(data), ex=300)

            broadcast_message = {
                'type': channel,
                'data': data,
                'timestamp': asyncio.get_event_loop().time() * 1000
            }

            await self.broadcast_message(broadcast_message)

        except Exception as e:
            logger.error(f"Error processing message from channel {message.get('channel', 'unknown')}: {e}")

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
        if self.pubsub:
            await self.pubsub.unsubscribe(*self.channels)
            await self.pubsub.close()

        logger.info("Redis consumer stopped")
