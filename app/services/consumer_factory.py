import os
from .consumer import BaseConsumerService
from .redis_consumer import RedisConsumerService
from .kafka_consumer import KafkaConsumerService

class ConsumerFactory:
    """Factory for creating and managing consumer services"""

    def __init__(self):
        self._consumer_instance = None

    def create_consumer(self) -> BaseConsumerService:
        """Create consumer based on environment configuration"""
        consumer_type = os.getenv("CONSUMER_TYPE", "redis").lower()

        if consumer_type == "redis":
            return RedisConsumerService()
        elif consumer_type == "kafka":
            return KafkaConsumerService()
        else:
            raise ValueError(f"Unsupported consumer type: {consumer_type}")

    def get_consumer(self) -> BaseConsumerService:
        """Get or create consumer instance"""
        if self._consumer_instance is None:
            self._consumer_instance = self.create_consumer()
        return self._consumer_instance

    async def start_consumer(self):
        """Start the consumer"""
        consumer = self.get_consumer()
        if not consumer.running:
            await consumer.start()

    async def stop_consumer(self):
        """Stop the consumer"""
        if self._consumer_instance:
            await self._consumer_instance.stop()
            self._consumer_instance = None

consumer_factory = ConsumerFactory()
