"""
app/core/config.py — PRODUCTION-READY CONFIGURATION FOR ARGO AI AGENT
Complete for Docker/PostgreSQL/ChromaAI/LLM, Pydantic v2 ready, and competition setup.
"""

import os
import sys
import platform
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path
from datetime import datetime
from pydantic_settings import BaseSettings
from pydantic import Field, field_validator, model_validator # v2
import re

logger = logging.getLogger("ARGO-CONFIG")

class ARGOProcessingConfig:
    """
    Central ARGO settings (not Pydantic) for NetCDF region classification & system info.
    """
    def __init__(self):
        # Indian Ocean boundaries
        self.INDIAN_OCEAN_BOUNDS = {
            "lat_min": -45.0, "lat_max": 35.0,
            "lon_min": 15.0,  "lon_max": 125.0
        }
        self.QC_FLAGS_ACCEPT = [b'1', b'2', b'5', b'8', 1, 2, 5, 8]
        self.DATA_DIR = "./data"
        self.NETCDF_DIR = "./data/netcdf"
        self.PROCESSED_DIR = "./data/processed"
        self.FAILED_DIR = "./data/failed"
        self.TEMP_DIR = "./data/temp"
        self.REGION_BOUNDARIES = {
            'Arabian Sea':  {'lat': (8.0, 30.0),   'lon': (50.0, 80.0)},
            'Bay of Bengal':{'lat': (5.0, 25.0),   'lon': (80.0, 100.0)},
            'Equatorial Indian Ocean':{'lat': (-12.0,12.0),'lon':(40.0,120.0)},
            'Southern Indian Ocean':{'lat': (-45.0, -12.0),'lon':(15.0,125.0)}
        }
        self.MIN_PROFILE_DEPTH = 200.0
        self.MAX_PROFILE_DEPTH = 6000.0
        self.MIN_TEMPERATURE = -2.0
        self.MAX_TEMPERATURE = 35.0
        self.MIN_SALINITY = 20.0
        self.MAX_SALINITY = 45.0
        self._create_directories()

    def _create_directories(self):
        for d in [self.DATA_DIR, self.NETCDF_DIR, self.PROCESSED_DIR, self.FAILED_DIR, self.TEMP_DIR]:
            Path(d).mkdir(exist_ok=True, parents=True)

    @staticmethod
    def classify_region(lat: float, lon: float) -> str:
        config = ARGOProcessingConfig()
        for region, bounds in config.REGION_BOUNDARIES.items():
            if bounds['lat'][0] <= lat <= bounds['lat'][1] and bounds['lon'][0] <= lon <= bounds['lon'][1]:
                return region
        if lat > 25: return "Northern Indian Ocean"
        if lat < -25: return "Southern Indian Ocean"
        if lon < 65: return "Western Indian Ocean"
        if lon > 95: return "Eastern Indian Ocean"
        return "Central Indian Ocean"

    @staticmethod
    def get_system_info() -> Dict[str, Any]:
        try:
            import psutil
            mem = psutil.virtual_memory()
            cpu = psutil.cpu_percent(interval=1)
            disk = psutil.disk_usage('/')
            system = {
                "memory_gb": round(mem.total/(1024**3),2),
                "mem_available_gb": round(mem.available/(1024**3),2),
                "memory_percent_used": mem.percent,
                "cpu_percent": cpu,
                "disk_total_gb": round(disk.total/(1024**3),2),
                "disk_free_gb": round(disk.free/(1024**3),2),
            }
        except ImportError:
            system = {}
        return {
            "python_version": sys.version,
            "platform": platform.system(),
            "platform_version": platform.version(),
            "processor": platform.processor(),
            "timestamp": datetime.utcnow().isoformat(),
            "system_metrics": system
        }


class Settings(BaseSettings):
    """
    Main configuration: docker-ready, LLM, Chroma, ARGO, robust field validation.
    """

    # --- Environment ---
    ENVIRONMENT: str = Field("development")
    DEBUG: bool = Field(True)
    SECRET_KEY: str = Field("development-secret-key")
    LOG_LEVEL: str = Field("INFO")
    # --- Docker/PostgreSQL ---
    POSTGRES_HOST: str = Field("localhost")
    POSTGRES_PORT: int = Field(5432)
    POSTGRES_DB: str = Field("indian_ocean_argo")
    POSTGRES_USER: str = Field("argo_user")
    POSTGRES_PASSWORD: str = Field("argo_password")
    # --- ChromaDB (Docker) ---
    CHROMA_HOST: str = Field("localhost")
    CHROMA_PORT: int = Field(8000)
    CHROMA_PERSIST_DIR: str = Field("./data/chroma")
    # --- AI/LLM/Gemini ---
    GEMINI_API_KEY: Optional[str] = None
    DEFAULT_LLM_MODEL: str = "gemini-1.5-flash"
    EMBEDDING_PROVIDER: str = "gemini"
    EMBEDDING_MODEL_NAME: str = "embedding-001"
    EMBEDDING_DIMENSION: int = 768
    EMBEDDING_BATCH_SIZE: int = 20
    LLM_TEMPERATURE: float = 0.1
    LLM_MAX_TOKENS: int = 2048
    # --- API ---
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8002
    # --- Other ---
    DATA_DIR: str = "./data"
    SAMPLES_DIR: str = "./data/samples"
    EXPORTS_DIR: str = "./data/exports"
    CORS_ORIGINS: List[str] = ["*"]
    # --- Competition/realtime ---
    DEMO_MODE: bool = False
    ENABLE_REAL_TIME_PROCESSING: bool = True

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"

    @property
    def GOOGLE_API_KEY(self): return self.GEMINI_API_KEY

    @property
    def CHROMA_PATH(self) -> str: return self.CHROMA_PERSIST_DIR

    @property
    def ARGO_CONFIG(self) -> ARGOProcessingConfig:
        """Singleton pattern for ARGO config."""
        if not hasattr(self, "_argo_config") or self._argo_config is None:
            self._argo_config = ARGOProcessingConfig()
        return self._argo_config

    @field_validator('ENVIRONMENT')
    @classmethod
    def environment_valid(cls, v):
        allowed = ["development","production","staging","testing"]
        if v not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of: {allowed}")
        return v

    @field_validator('LOG_LEVEL')
    @classmethod
    def loglevel_valid(cls, v):
        allowed = ["DEBUG","INFO","WARNING","ERROR","CRITICAL"]
        if v.upper() not in allowed:
            raise ValueError(f'LOG_LEVEL must be one of: {allowed}')
        return v.upper()

    @field_validator('LLM_TEMPERATURE')
    @classmethod
    def temperature_valid(cls, v):
        if not (0.0 <= v <= 2.0):
            raise ValueError('LLM_TEMPERATURE must be between 0.0 and 2.0')
        return v

    @field_validator('EMBEDDING_BATCH_SIZE')
    @classmethod
    def embedding_batch_valid(cls, v):
        if not (1 <= v <= 100):
            raise ValueError('EMBEDDING_BATCH_SIZE must be between 1 and 100')
        return v

    # More validators can be added for other fields

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Directory creation for Docker persistent volumes
        required_dirs = [self.DATA_DIR, self.SAMPLES_DIR, self.EXPORTS_DIR, self.CHROMA_PERSIST_DIR]
        for d in required_dirs:
            Path(d).mkdir(exist_ok=True, parents=True)
        # System info/logging
        logger.setLevel(self.LOG_LEVEL)
        logger.info("ARGO Config initialized: Docker/Postgres/Chroma/LLM ready")

# Singleton export
settings = Settings()
def get_argo_config() -> ARGOProcessingConfig: return settings.ARGO_CONFIG

logger.info("✅ Config initialized (Docker & production ready)")
logger.info(f"🏦 Postgres DB: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}  Chroma: {settings.CHROMA_HOST}:{settings.CHROMA_PORT}")
logger.info(f"🧠 LLM Model: {settings.DEFAULT_LLM_MODEL}  Embedding: {settings.EMBEDDING_MODEL_NAME} ({settings.EMBEDDING_DIMENSION}D)")
