from enum import Enum
from typing import Dict
from pydantic_settings import BaseSettings
from dotenv import find_dotenv
from pydantic import Field, HttpUrl


class Feed(str, Enum):
    VEHICLE_POSITIONS = 'vehicle_positions'
    TRIP_UPDATES = 'trip_updates'
    SERVICE_ALERTS = 'service_alerts'


class GTFSConfig(BaseSettings):
    api_key: str = Field(..., env='API_KEY')
    vp_feed_url: HttpUrl = Field(..., env='VP_FEED_URL')
    tu_feed_url: HttpUrl = Field(..., env='TU_FEED_URL')
    sa_feed_url: HttpUrl = Field(..., env='SA_FEED_URL')
    vp_poll_interval: int = Field(30, env='VP_POLL_INTERVAL')
    tu_poll_interval: int = Field(60, env='TU_POLL_INTERVAL')

    redis_url: str = Field('redis://localhost:6379', env='REDIS_URL')
    database_url: str = Field(
        'postgresql+asyncpg://airflow:airflow@postgres:5432/gtfs_static',
        env='DATABASE_URL'
    )

    request_timeout: int = Field(30, env='REQUEST_TIMEOUT')
    max_retries: int = Field(3, env='MAX_RETRIES')

    class Config:
        env_file = find_dotenv(".env")
        env_file_encoding = 'utf-8'

    @property
    def feed_urls(self) -> Dict[Feed, str]:
        return {
            Feed.VEHICLE_POSITIONS: str(self.vp_feed_url),
            Feed.TRIP_UPDATES: str(self.tu_feed_url),
            Feed.SERVICE_ALERTS: str(self.sa_feed_url),
        }

    @property
    def intervals(self) -> Dict[Feed, int]:
        return {
            Feed.VEHICLE_POSITIONS: self.vp_poll_interval,
            Feed.TRIP_UPDATES: self.tu_poll_interval,
        }
