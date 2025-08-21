from fastapi import Request
from services.consumer import BaseConsumerService
from core.cache import get_redis

def get_consumer_service(request: Request) -> BaseConsumerService:
    return request.app.state.consumer_service

def get_redis_dependency():
    return get_redis()
