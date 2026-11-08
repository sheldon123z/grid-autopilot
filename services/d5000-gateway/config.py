from enum import Enum, StrEnum
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class D5000Mode(StrEnum):
    MOCK = "mock"
    REAL = "real"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Service
    PORT: int = 8300
    SERVICE_NAME: str = "d5000-gateway"
    VERSION: str = "0.1.0"
    DEBUG: bool = False

    # D5000 mode
    D5000_MODE: D5000Mode = D5000Mode.MOCK

    # Real mode: IEC 104 connection
    D5000_IEC104_HOST: str = "localhost"
    D5000_IEC104_PORT: int = 2404
    D5000_COMMON_ADDRESS: int = 1

    # Real mode: CIM/E API
    D5000_CIM_API_URL: str = "http://d5000-cim-server/api/cim"

    # Real mode: OMS
    D5000_OMS_BASE_URL: str = "http://oms-server:8080/api/v1"

    # Mock: PandaPower network size
    PANDAPOWER_NETWORK_SIZE: str = "case118"  # case14 | case33bw | case118 | case300
    CALC_INTERVAL_SECONDS: float = 2.0

    # Kafka
    KAFKA_BOOTSTRAP_SERVERS: str = "localhost:9092"
    KAFKA_ENABLED: bool = False  # Mock 下默认关闭，避免依赖 Kafka


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
