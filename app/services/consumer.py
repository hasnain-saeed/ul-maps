import asyncio
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, Set

logger = logging.getLogger(__name__)

class BaseConsumerService(ABC):
    """Abstract base class for consumer services"""

    def __init__(self):
        self.running = False
        self.clients: Set[asyncio.Queue] = set()

    def add_client(self, client_queue: asyncio.Queue):
        """Add a client queue for broadcasting"""
        self.clients.add(client_queue)
        logger.info(f"Client added. Total clients: {len(self.clients)}")

    def remove_client(self, client_queue: asyncio.Queue):
        """Remove a client queue"""
        self.clients.discard(client_queue)
        logger.info(f"Client removed. Total clients: {len(self.clients)}")

    async def broadcast_message(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        if not self.clients:
            return

        clients_to_remove = []

        for client_queue in self.clients.copy():
            try:
                await asyncio.wait_for(client_queue.put(message), timeout=0.1)
            except (asyncio.TimeoutError, asyncio.QueueFull):
                clients_to_remove.append(client_queue)
                logger.warning("Removing slow/full client queue")
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                clients_to_remove.append(client_queue)

        for client_queue in clients_to_remove:
            self.remove_client(client_queue)

    @abstractmethod
    async def start(self):
        """Start the consumer service"""
        pass

    @abstractmethod
    async def stop(self):
        """Stop the consumer service"""
        pass

    @abstractmethod
    async def get_latest_data(self, data_type: str) -> Dict[str, Any]:
        """Get latest cached data"""
        pass
