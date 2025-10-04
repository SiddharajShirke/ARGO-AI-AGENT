"""
app/core/database.py - PRODUCTION-READY DOCKER-COMPATIBLE DATABASE MODULE
🐳 Docker PostgreSQL integration with async support
🌊 Complete ARGO profile models with scientific parameters  
🔧 Production-grade connection management and performance monitoring
🏆 Competition-ready with comprehensive analytics and health checks
"""

import asyncio
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Generator
from contextlib import asynccontextmanager
import json

# SQLAlchemy imports (async)
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Text, Index, Boolean, 
    ForeignKey, func, and_, or_, select, delete, update
)
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.pool import QueuePool

# Import settings
from app.core.config import settings

logger = logging.getLogger("ARGO-DATABASE")

# ==================== DECLARATIVE BASE ====================

class Base(DeclarativeBase):
    """Base class for all database models"""
    pass

# ==================== ENHANCED ARGO PROFILE MODEL ====================

class ARGOProfile(Base):
    """
    🌊 COMPLETE ARGO Profile Model - Production Ready
    Supports real NetCDF processing with full oceanographic parameters
    """
    __tablename__ = "argo_profiles"

    # ==================== PRIMARY IDENTIFICATION ====================
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    float_id = Column(String(20), nullable=False, index=True)
    cycle_number = Column(Integer, nullable=False, index=True)
    profile_date = Column(DateTime, nullable=False, index=True)

    # ==================== GEOGRAPHIC DATA ====================
    latitude = Column(Float, nullable=False, index=True)
    longitude = Column(Float, nullable=False, index=True)
    ocean_region = Column(String(50), nullable=False, index=True)
    subregion = Column(String(50), index=True)

    # ==================== SURFACE OCEANOGRAPHIC DATA ====================
    surface_temperature = Column(Float)
    surface_salinity = Column(Float)
    surface_pressure = Column(Float, default=0.0)
    surface_density = Column(Float)

    # ==================== WATER COLUMN STRUCTURE ====================
    max_depth = Column(Float, nullable=False)
    num_levels = Column(Integer)
    mixed_layer_depth = Column(Float)
    thermocline_depth = Column(Float)
    halocline_depth = Column(Float)
    barrier_layer_thickness = Column(Float)

    # ==================== PROFILE STATISTICS ====================
    temperature_range = Column(Float)
    salinity_range = Column(Float)
    temp_mean = Column(Float)
    temp_std = Column(Float)
    salinity_mean = Column(Float)
    salinity_std = Column(Float)
    deep_temperature = Column(Float)  # Temperature below 1000m

    # ==================== ADVANCED OCEANOGRAPHIC PARAMETERS ====================
    potential_density = Column(Float)
    buoyancy_frequency = Column(Float)  # Brunt-Väisälä frequency
    gradient_richardson_number = Column(Float)
    spice = Column(Float)  # Spiciness parameter
    turner_angle = Column(Float)
    stratification_index = Column(Float)
    stability_ratio = Column(Float)

    # ==================== DATA QUALITY & COMPLETENESS ====================
    data_quality_score = Column(Float, nullable=False, default=1.0, index=True)
    quality_score = Column(Float, nullable=False, default=0.5, index=True)
    profile_completeness = Column(Float, nullable=False, default=0.0)
    qc_good_data_ratio = Column(Float, default=1.0)
    overall_qc_flag = Column(String(1), default='1')

    # ==================== DATA AVAILABILITY FLAGS ====================
    has_temperature = Column(Boolean, default=True)
    has_salinity = Column(Boolean, default=True)
    has_pressure = Column(Boolean, default=True)
    has_oxygen = Column(Boolean, default=False)
    has_ph = Column(Boolean, default=False)
    has_nitrate = Column(Boolean, default=False)
    has_chlorophyll = Column(Boolean, default=False)

    # ==================== FULL PROFILE DATA (JSON) ====================
    temperature_profile = Column(JSONB)  # Complete T profile as JSON array
    salinity_profile = Column(JSONB)     # Complete S profile as JSON array
    pressure_profile = Column(JSONB)     # Complete P profile as JSON array
    density_profile = Column(JSONB)      # Complete density profile

    # ==================== BGC DATA (WHEN AVAILABLE) ====================
    oxygen_profile = Column(JSONB)       # Dissolved oxygen profile
    ph_profile = Column(JSONB)           # pH profile
    nitrate_profile = Column(JSONB)      # Nitrate profile
    chlorophyll_profile = Column(JSONB)  # Chlorophyll profile

    # ==================== QUALITY CONTROL FLAGS ====================
    temperature_qc = Column(JSONB)       # QC flags for temperature
    salinity_qc = Column(JSONB)          # QC flags for salinity  
    pressure_qc = Column(JSONB)          # QC flags for pressure

    # ==================== PROCESSING METADATA ====================
    data_mode = Column(String(1), default='R', index=True)  # R/D/A
    file_path = Column(String(500))
    processing_time_ms = Column(Float, default=0.0)
    processing_date = Column(DateTime, default=datetime.utcnow)
    
    # ==================== REGIONAL & SEASONAL CONTEXT ====================
    monsoon_season = Column(String(20), index=True)
    regional_characteristics = Column(Text)
    seasonal_context = Column(Text)

    # ==================== VECTOR EMBEDDING STATUS ====================
    embedding_generated = Column(Boolean, default=False, index=True)
    embedding_model = Column(String(50))
    embedding_dimension = Column(Integer)

    # ==================== SYSTEM METADATA ====================
    data_source = Column(String(100), default="ARGO")
    platform_type = Column(String(50))
    sensor_type = Column(String(100))
    position_accuracy = Column(String(10))
    time_accuracy = Column(String(10))
    processing_level = Column(String(20), default="real_time")

    # ==================== ANALYTICS & MONITORING ====================
    last_accessed = Column(DateTime)
    access_count = Column(Integer, default=0)
    profile_summary = Column(Text)
    scientific_summary = Column(Text)

    # ==================== TIMESTAMPS ====================
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # ==================== COMPREHENSIVE INDEXES ====================
    __table_args__ = (
        # Primary search indexes
        Index('idx_location_time_quality', 'latitude', 'longitude', 'profile_date', 'quality_score'),
        Index('idx_region_season_quality', 'ocean_region', 'monsoon_season', 'quality_score'),
        Index('idx_float_trajectory', 'float_id', 'profile_date', 'cycle_number'),
        
        # Scientific parameter indexes
        Index('idx_surface_params', 'surface_temperature', 'surface_salinity', 'quality_score'),
        Index('idx_mixed_layer_analysis', 'mixed_layer_depth', 'thermocline_depth', 'ocean_region'),
        Index('idx_water_mass_analysis', 'potential_density', 'spice', 'ocean_region'),
        
        # Competition-ready indexes
        Index('idx_competition_search', 'ocean_region', 'data_mode', 'quality_score', 'profile_date'),
        Index('idx_high_quality_profiles', 'quality_score', 'profile_completeness', 'embedding_generated'),
        Index('idx_processing_status', 'embedding_generated', 'data_mode', 'processing_date'),
        
        # Performance monitoring
        Index('idx_access_analytics', 'last_accessed', 'access_count', 'quality_score'),
        
        # Unique constraint
        Index('idx_unique_profile', 'float_id', 'cycle_number', unique=True),
    )

    def __repr__(self):
        return (f"<ARGOProfile(float_id='{self.float_id}', "
                f"cycle={self.cycle_number}, "
                f"region='{self.ocean_region}', "
                f"quality={self.quality_score:.2f})>")

    def to_dict(self) -> Dict[str, Any]:
        """Convert model to dictionary for API responses"""
        result = {}
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            if isinstance(value, datetime):
                result[column.name] = value.isoformat()
            elif isinstance(value, uuid.UUID):
                result[column.name] = str(value)
            else:
                result[column.name] = value
        return result

    @property
    def is_high_quality(self) -> bool:
        """Check if profile meets high quality standards"""
        return (
            (self.quality_score or 0) >= 0.7 and
            (self.profile_completeness or 0) >= 0.5 and
            self.has_temperature and
            self.has_salinity and
            self.overall_qc_flag in ['1', '2', '5']
        )

    @property
    def is_competition_ready(self) -> bool:
        """Check if profile is ready for competition demo"""
        return (
            self.is_high_quality and
            self.embedding_generated and
            self.scientific_summary is not None and
            self.regional_characteristics is not None
        )

    @property
    def oceanographic_summary(self) -> Dict[str, Any]:
        """Get comprehensive oceanographic summary"""
        return {
            "identification": {
                "float_id": self.float_id,
                "cycle_number": self.cycle_number,
                "profile_date": self.profile_date.isoformat() if self.profile_date else None
            },
            "location": {
                "latitude": self.latitude,
                "longitude": self.longitude,
                "region": self.ocean_region,
                "subregion": self.subregion
            },
            "surface_conditions": {
                "temperature": self.surface_temperature,
                "salinity": self.surface_salinity,
                "density": self.surface_density
            },
            "vertical_structure": {
                "max_depth": self.max_depth,
                "mixed_layer_depth": self.mixed_layer_depth,
                "thermocline_depth": self.thermocline_depth,
                "num_levels": self.num_levels
            },
            "data_quality": {
                "quality_score": self.quality_score,
                "completeness": self.profile_completeness,
                "qc_flag": self.overall_qc_flag,
                "has_bgc_data": any([self.has_oxygen, self.has_ph, self.has_nitrate, self.has_chlorophyll])
            },
            "seasonal_context": {
                "season": self.monsoon_season,
                "regional_characteristics": self.regional_characteristics
            }
        }

    def get_profile_data(self, parameter: str) -> Optional[List[float]]:
        """Extract specific parameter profile data"""
        profile_map = {
            'temperature': self.temperature_profile,
            'salinity': self.salinity_profile,
            'pressure': self.pressure_profile,
            'density': self.density_profile,
            'oxygen': self.oxygen_profile,
            'ph': self.ph_profile,
            'nitrate': self.nitrate_profile,
            'chlorophyll': self.chlorophyll_profile
        }
        
        profile_data = profile_map.get(parameter.lower())
        if isinstance(profile_data, list):
            return profile_data
        elif isinstance(profile_data, dict):
            return profile_data.get('values', [])
        return None

    def update_access_metrics(self):
        """Update access tracking for analytics"""
        self.last_accessed = datetime.utcnow()
        self.access_count = (self.access_count or 0) + 1

# ==================== DATA PROCESSING LOG MODEL ====================

class DataProcessingLog(Base):
    """
    📊 Comprehensive processing log for monitoring and debugging
    Tracks all ARGO data processing operations with detailed metrics
    """
    __tablename__ = "data_processing_logs"

    # Core identification
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    operation_type = Column(String(50), nullable=False, index=True)
    operation_subtype = Column(String(50), index=True)
    operation_status = Column(String(20), nullable=False, index=True)

    # Processing metrics
    records_processed = Column(Integer, default=0)
    records_accepted = Column(Integer, default=0)
    records_rejected = Column(Integer, default=0)
    processing_time_seconds = Column(Float)

    # Performance metrics
    memory_usage_mb = Column(Float)
    cpu_usage_percent = Column(Float)
    network_io_mb = Column(Float)
    disk_io_mb = Column(Float)

    # Detailed timing
    start_time = Column(DateTime, default=datetime.utcnow, index=True)
    end_time = Column(DateTime)
    download_time_seconds = Column(Float)
    parsing_time_seconds = Column(Float)
    database_time_seconds = Column(Float)
    embedding_time_seconds = Column(Float)

    # Error handling
    error_count = Column(Integer, default=0)
    error_message = Column(Text)
    failed_files = Column(JSONB)
    retry_count = Column(Integer, default=0)

    # Context and configuration
    processing_parameters = Column(JSONB)
    system_info = Column(JSONB)
    source_files = Column(ARRAY(String))

    # Quality metrics
    average_quality_score = Column(Float)
    high_quality_ratio = Column(Float)
    regional_distribution = Column(JSONB)
    temporal_coverage = Column(JSONB)

    __table_args__ = (
        Index('idx_processing_timeline', 'start_time', 'operation_type', 'operation_status'),
        Index('idx_performance_analysis', 'processing_time_seconds', 'memory_usage_mb'),
        Index('idx_error_tracking', 'error_count', 'operation_status', 'start_time'),
    )

    def __repr__(self):
        return (f"<DataProcessingLog(type='{self.operation_type}', "
                f"status='{self.operation_status}', "
                f"processed={self.records_processed})>")

    @property
    def success_rate(self) -> float:
        """Calculate processing success rate"""
        if self.records_processed == 0:
            return 0.0
        return self.records_accepted / self.records_processed

    @property
    def processing_rate(self) -> float:
        """Calculate records processed per second"""
        if not self.processing_time_seconds or self.processing_time_seconds == 0:
            return 0.0
        return self.records_processed / self.processing_time_seconds

# ==================== SYSTEM HEALTH MODEL ====================

class SystemHealth(Base):
    """
    🏥 System health monitoring for competition demos
    Real-time status and performance tracking
    """
    __tablename__ = "system_health"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recorded_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Database metrics
    total_profiles = Column(Integer, default=0)
    high_quality_profiles = Column(Integer, default=0)
    recent_profiles = Column(Integer, default=0)
    avg_query_time_ms = Column(Float)
    active_connections = Column(Integer)

    # Performance metrics
    cache_hit_rate = Column(Float)
    vector_db_size = Column(Integer)
    embedding_generation_time_ms = Column(Float)
    requests_per_hour = Column(Integer)
    error_rate = Column(Float)

    # System resources
    cpu_usage_percent = Column(Float)
    memory_usage_percent = Column(Float)
    disk_usage_percent = Column(Float)
    network_latency_ms = Column(Float)

    # Application metrics
    argo_processing_active = Column(Boolean, default=False)
    background_tasks_running = Column(Integer, default=0)
    api_response_time_ms = Column(Float)
    concurrent_users = Column(Integer, default=0)

    # Health status
    overall_health = Column(String(20), default='healthy')
    alerts_active = Column(Integer, default=0)
    alert_messages = Column(JSONB)
    uptime_seconds = Column(Integer)

    # Regional distribution
    arabian_sea_profiles = Column(Integer, default=0)
    bay_of_bengal_profiles = Column(Integer, default=0)
    equatorial_profiles = Column(Integer, default=0)
    southern_ocean_profiles = Column(Integer, default=0)

    __table_args__ = (
        Index('idx_health_timeline', 'recorded_at', 'overall_health'),
        Index('idx_performance_monitoring', 'avg_query_time_ms', 'cpu_usage_percent'),
    )

# ==================== ASYNC DATABASE MANAGER ====================

class AsyncDatabaseManager:
    """
    🐳 Docker-compatible async database manager
    Production-ready with comprehensive error handling and monitoring
    """

    def __init__(self):
        self.engine = None
        self.async_session = None
        self._query_count = 0
        self._total_query_time = 0.0
        self._initialize_engine()

    def _initialize_engine(self):
        """Initialize async database engine for Docker containers"""
        try:
            # Docker-compatible connection string
            database_url = settings.DATABASE_URL
            
            logger.info(f"🐳 Connecting to PostgreSQL: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}")

            self.engine = create_async_engine(
                database_url,
                echo=settings.DEBUG,
                pool_size=15,
                max_overflow=30,
                pool_timeout=60,
                pool_recycle=3600,
                pool_pre_ping=True,
                connect_args={
                    "server_settings": {
                        "application_name": "argo_ai_agent_docker",
                        "statement_timeout": "300000",  # 5 minutes
                        "idle_in_transaction_session_timeout": "600000"  # 10 minutes
                    }
                }
            )

            # Create async session factory
            self.async_session = async_sessionmaker(
                bind=self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )

            logger.info("✅ Async database engine initialized successfully")

        except Exception as e:
            logger.error(f"❌ Failed to initialize database engine: {e}")
            raise

    @asynccontextmanager
    async def get_session(self):
        """Async context manager for database sessions"""
        if not self.async_session:
            raise RuntimeError("Database not initialized")

        session = self.async_session()
        start_time = time.time()

        try:
            yield session
            await session.commit()

            # Track performance
            query_time = time.time() - start_time
            self._query_count += 1
            self._total_query_time += query_time

            if query_time > 1.0:
                logger.warning(f"⚠️ Slow query detected: {query_time:.2f}s")

        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Database session error: {e}")
            raise
        finally:
            await session.close()

    async def create_tables(self):
        """Create all database tables"""
        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            
            logger.info("✅ All database tables created successfully")
            await self._verify_table_structure()

        except Exception as e:
            logger.error(f"❌ Table creation failed: {e}")
            raise

    async def _verify_table_structure(self):
        """Verify database tables exist with expected structure"""
        try:
            async with self.get_session() as session:
                tables = ['argo_profiles', 'data_processing_logs', 'system_health']
                
                for table_name in tables:
                    result = await session.execute(
                        f"SELECT COUNT(*) FROM information_schema.tables WHERE table_name = '{table_name}'"
                    )
                    count = result.scalar()
                    
                    if count > 0:
                        logger.info(f"✅ Table '{table_name}' verified")
                    else:
                        logger.warning(f"⚠️ Table '{table_name}' not found")

        except Exception as e:
            logger.warning(f"⚠️ Table verification failed: {e}")

    async def health_check(self) -> Dict[str, Any]:
        """Comprehensive database health check"""
        start_time = time.time()
        health_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "database_connected": False,
            "response_time_ms": 0.0,
            "profile_count": 0,
            "recent_profiles": 0,
            "high_quality_profiles": 0,
            "average_query_time_ms": 0.0,
            "connection_info": {},
            "errors": []
        }

        try:
            async with self.get_session() as session:
                # Basic connectivity test
                result = await session.execute("SELECT 1")
                health_check_result = result.scalar()
                health_data["database_connected"] = (health_check_result == 1)

                if health_data["database_connected"]:
                    # Profile count
                    result = await session.execute(select(func.count(ARGOProfile.id)))
                    health_data["profile_count"] = result.scalar() or 0

                    # Recent profiles (last 24 hours)
                    yesterday = datetime.utcnow() - timedelta(days=1)
                    result = await session.execute(
                        select(func.count(ARGOProfile.id)).where(
                            ARGOProfile.created_at >= yesterday
                        )
                    )
                    health_data["recent_profiles"] = result.scalar() or 0

                    # High quality profiles
                    result = await session.execute(
                        select(func.count(ARGOProfile.id)).where(
                            and_(
                                ARGOProfile.quality_score >= 0.7,
                                ARGOProfile.profile_completeness >= 0.5
                            )
                        )
                    )
                    health_data["high_quality_profiles"] = result.scalar() or 0

                    # Performance metrics
                    if self._query_count > 0:
                        health_data["average_query_time_ms"] = (
                            self._total_query_time / self._query_count
                        ) * 1000

                    # Connection info
                    pool = self.engine.pool
                    health_data["connection_info"] = {
                        "pool_size": pool.size(),
                        "checked_in": pool.checkedin(),
                        "checked_out": pool.checkedout(),
                        "overflow": pool.overflow() if hasattr(pool, 'overflow') else 0
                    }

        except Exception as e:
            health_data["database_connected"] = False
            health_data["errors"].append(str(e))
            logger.error(f"❌ Health check failed: {e}")

        health_data["response_time_ms"] = (time.time() - start_time) * 1000
        return health_data

    async def get_competition_stats(self) -> Dict[str, Any]:
        """Get statistics optimized for competition presentation"""
        try:
            async with self.get_session() as session:
                # Regional distribution
                regional_result = await session.execute(
                    select(
                        ARGOProfile.ocean_region,
                        func.count(ARGOProfile.id).label('count'),
                        func.avg(ARGOProfile.surface_temperature).label('avg_temp'),
                        func.avg(ARGOProfile.surface_salinity).label('avg_sal'),
                        func.avg(ARGOProfile.quality_score).label('avg_quality')
                    ).group_by(ARGOProfile.ocean_region)
                )
                regional_stats = regional_result.all()

                # Quality distribution
                quality_result = await session.execute(
                    select(
                        func.sum(func.case((ARGOProfile.quality_score >= 0.8, 1), else_=0)).label('excellent'),
                        func.sum(func.case((and_(ARGOProfile.quality_score >= 0.6, ARGOProfile.quality_score < 0.8), 1), else_=0)).label('good'),
                        func.sum(func.case((ARGOProfile.quality_score < 0.6, 1), else_=0)).label('fair')
                    )
                )
                quality_stats = quality_result.first()

                return {
                    "regional_distribution": [
                        {
                            "region": stat.ocean_region,
                            "count": stat.count,
                            "avg_temperature": float(stat.avg_temp) if stat.avg_temp else None,
                            "avg_salinity": float(stat.avg_sal) if stat.avg_sal else None,
                            "avg_quality": float(stat.avg_quality) if stat.avg_quality else None
                        }
                        for stat in regional_stats
                    ],
                    "quality_distribution": {
                        "excellent": int(quality_stats.excellent or 0),
                        "good": int(quality_stats.good or 0),
                        "fair": int(quality_stats.fair or 0)
                    }
                }

        except Exception as e:
            logger.error(f"❌ Competition stats failed: {e}")
            return {"error": str(e)}

    async def bulk_insert_profiles(self, profiles_data: List[Dict[str, Any]]) -> int:
        """Optimized bulk insert with error handling"""
        if not profiles_data:
            return 0

        try:
            async with self.get_session() as session:
                # Ensure all profiles have default values
                for profile in profiles_data:
                    self._ensure_profile_defaults(profile)

                # Create profile objects
                profiles = [ARGOProfile(**profile_data) for profile_data in profiles_data]
                
                # Bulk insert
                session.add_all(profiles)
                await session.commit()

                logger.info(f"✅ Bulk inserted {len(profiles)} ARGO profiles")
                return len(profiles)

        except Exception as e:
            logger.error(f"❌ Bulk insert failed: {e}")
            return 0

    def _ensure_profile_defaults(self, profile: Dict[str, Any]) -> None:
        """Ensure profile has all required default values"""
        defaults = {
            'quality_score': 0.5,
            'profile_completeness': 0.0,
            'data_mode': 'R',
            'overall_qc_flag': '1',
            'embedding_generated': False,
            'access_count': 0,
            'processing_time_ms': 0.0,
            'data_quality_score': 1.0,
            'qc_good_data_ratio': 1.0
        }

        for key, default_value in defaults.items():
            if key not in profile:
                profile[key] = default_value

    async def record_processing_log(self, log_data: Dict[str, Any]) -> bool:
        """Record processing operation log"""
        try:
            async with self.get_session() as session:
                processing_log = DataProcessingLog(**log_data)
                session.add(processing_log)
                await session.commit()
                return True

        except Exception as e:
            logger.error(f"❌ Failed to record processing log: {e}")
            return False

    async def record_system_health(self, health_data: Dict[str, Any]) -> bool:
        """Record system health snapshot"""
        try:
            async with self.get_session() as session:
                health_record = SystemHealth(**health_data)
                session.add(health_record)
                await session.commit()
                return True

        except Exception as e:
            logger.error(f"❌ Failed to record system health: {e}")
            return False

# ==================== GLOBAL INSTANCES & UTILITY FUNCTIONS ====================

# Global database manager instance
db_manager = AsyncDatabaseManager()

async def get_async_session():
    """Get async database session for dependency injection"""
    async with db_manager.get_session() as session:
        yield session

async def create_tables():
    """Create all database tables"""
    await db_manager.create_tables()

async def check_connection() -> bool:
    """Check database connection health"""
    health = await db_manager.health_check()
    return health.get("database_connected", False)

async def get_stats() -> Dict[str, Any]:
    """Get comprehensive database statistics"""
    try:
        health = await db_manager.health_check()
        competition_stats = await db_manager.get_competition_stats()
        
        return {
            "health": health,
            "competition_stats": competition_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"❌ Failed to get stats: {e}")
        return {"error": str(e)}

# Competition-specific utilities
async def get_profiles_for_region(region: str, limit: int = 1000) -> List[Dict[str, Any]]:
    """Get profiles for specific region optimized for competition demos"""
    try:
        async with db_manager.get_session() as session:
            result = await session.execute(
                select(ARGOProfile)
                .where(
                    and_(
                        ARGOProfile.ocean_region == region,
                        ARGOProfile.quality_score >= 0.5,
                        ARGOProfile.embedding_generated == True
                    )
                )
                .order_by(ARGOProfile.profile_date.desc())
                .limit(limit)
            )
            profiles = result.scalars().all()
            
            # Update access metrics
            for profile in profiles:
                profile.update_access_metrics()
            
            await session.commit()
            
            return [profile.to_dict() for profile in profiles]

    except Exception as e:
        logger.error(f"❌ Failed to get profiles for region {region}: {e}")
        return []

async def get_high_quality_profiles(limit: int = 500) -> List[Dict[str, Any]]:
    """Get high-quality profiles for competition demonstrations"""
    try:
        async with db_manager.get_session() as session:
            result = await session.execute(
                select(ARGOProfile)
                .where(
                    and_(
                        ARGOProfile.quality_score >= 0.8,
                        ARGOProfile.profile_completeness >= 0.7,
                        ARGOProfile.embedding_generated == True
                    )
                )
                .order_by(ARGOProfile.quality_score.desc())
                .limit(limit)
            )
            profiles = result.scalars().all()
            
            return [profile.to_dict() for profile in profiles]

    except Exception as e:
        logger.error(f"❌ Failed to get high-quality profiles: {e}")
        return []

async def prepare_demo_data() -> Dict[str, Any]:
    """Prepare optimized dataset for competition demo"""
    try:
        return {
            "arabian_sea_profiles": await get_profiles_for_region("Arabian Sea", 50),
            "bay_of_bengal_profiles": await get_profiles_for_region("Bay of Bengal", 50),
            "high_quality_showcase": await get_high_quality_profiles(25),
            "system_health": await db_manager.health_check(),
            "competition_stats": await db_manager.get_competition_stats()
        }
    except Exception as e:
        logger.error(f"❌ Demo data preparation failed: {e}")
        return {"error": str(e)}

# Legacy compatibility
db = db_manager

# ==================== INITIALIZATION ====================

logger.info("🐳 Docker-compatible async database module loaded")
logger.info(f"📊 Database: {settings.POSTGRES_HOST}:{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}")
logger.info("🌊 Models: ARGOProfile, DataProcessingLog, SystemHealth")
logger.info("✅ Production-ready database infrastructure initialized")
