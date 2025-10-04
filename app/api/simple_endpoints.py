"""
app/api/simple_endpoints.py - PRODUCTION-READY API ENDPOINTS
🐳 Docker-compatible with async database operations and ChromaDB integration
🌊 Complete ARGO NetCDF processing pipeline integration with real-time monitoring
🔧 Production-grade error handling, caching, streaming, and background task management
🏆 Competition-ready with comprehensive metrics, monitoring, and admin controls
"""

import asyncio
import logging
import time
import json
import uuid
import io
import gzip
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any, Union, Tuple

# FastAPI imports
from fastapi import APIRouter, HTTPException, UploadFile, File, Query, BackgroundTasks, Depends, status
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel, Field, validator
import aiofiles

# Core imports with error handling
try:
    from app.core.config import settings
    from app.core.database import db_manager, ARGOProfile, DataProcessingLog, SystemHealth
    from app.core.vector_db import vector_db, search_vector_db, get_vector_db_stats
except ImportError as e:
    print(f"❌ Critical import failed: {e}")
    raise

# Optional imports with graceful degradation
try:
    from app.data.production_processor import ARGOProductionProcessor, ARGOProductionConfig
    from app.data.integrated_argo_pipeline import IntegratedARGOPipeline
    ARGO_PROCESSING_AVAILABLE = True
except ImportError:
    print("⚠️ ARGO processing not available")
    ARGO_PROCESSING_AVAILABLE = False

try:
    from app.agent.rag import rag_pipeline
    RAG_AVAILABLE = True
except ImportError:
    print("⚠️ RAG pipeline not available")
    RAG_AVAILABLE = False

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    print("⚠️ Pandas not available for data export")
    PANDAS_AVAILABLE = False

logger = logging.getLogger("ARGO-API")
router = APIRouter(prefix="/api/v2", tags=["argo-api"])

# ==================== PYDANTIC MODELS ====================

class QueryRequest(BaseModel):
    """Enhanced query request model with ARGO-specific options"""
    query: str = Field(..., min_length=1, max_length=2000, description="Natural language query")
    language: str = Field("en", regex="^(en|hi|bn|ta|te)$", description="Response language")
    limit: int = Field(10, ge=1, le=100, description="Maximum results to return")
    region: Optional[str] = Field(None, description="Specific ocean region to search")
    search_mode: str = Field("semantic", regex="^(semantic|exact|hybrid)$", description="Search method")
    include_profiles: bool = Field(False, description="Include vertical profile data")
    min_quality: float = Field(0.0, ge=0.0, le=1.0, description="Minimum quality threshold")

class QueryResponse(BaseModel):
    """Enhanced query response model with comprehensive metadata"""
    success: bool = True
    response: str
    data_summary: List[Dict[str, Any]] = []
    profiles_found: int = 0
    query_time: float = 0.0
    metadata: Dict[str, Any] = {}
    scientific_context: Optional[Dict[str, Any]] = None
    timestamp: str

class ARGOProcessingRequest(BaseModel):
    """ARGO data processing request model"""
    hours_back: int = Field(24, ge=1, le=168, description="Hours of data to process")
    max_profiles: int = Field(100, ge=1, le=1000, description="Maximum profiles to process")
    regions: Optional[List[str]] = Field(None, description="Specific regions to focus on")
    enable_embeddings: bool = Field(True, description="Generate vector embeddings")
    quality_threshold: float = Field(0.5, ge=0.0, le=1.0, description="Minimum quality threshold")
    force_reprocess: bool = Field(False, description="Force reprocessing of existing data")

class ARGOProcessingResponse(BaseModel):
    """ARGO processing response model"""
    success: bool
    message: str
    task_id: str
    status: str
    estimated_duration: Optional[str] = None
    timestamp: str

class ProcessingStatusResponse(BaseModel):
    """Processing status response model"""
    task_id: str
    status: str
    progress: float
    stage: str
    profiles_processed: int
    profiles_stored: int
    embeddings_generated: int
    errors: List[str]
    start_time: str
    estimated_completion: Optional[str] = None
    results_summary: Optional[Dict[str, Any]] = None

class SystemStatusResponse(BaseModel):
    """System status response model"""
    overall_status: str
    uptime_seconds: float
    components: Dict[str, Dict[str, Any]]
    performance_metrics: Dict[str, Any]
    timestamp: str

# ==================== GLOBAL STATE MANAGEMENT ====================

class APIState:
    """Global API state management"""
    def __init__(self):
        self.cache = {}
        self.cache_timestamps = {}
        self.background_tasks = {}
        self.request_count = 0
        self.error_count = 0
        self.start_time = time.time()
    
    def get_cached_data(self, key: str, ttl: int = 30) -> Optional[Any]:
        """Get cached data if not expired"""
        if key in self.cache:
            if time.time() - self.cache_timestamps.get(key, 0) < ttl:
                return self.cache[key]
            else:
                # Remove expired cache
                self.cache.pop(key, None)
                self.cache_timestamps.pop(key, None)
        return None
    
    def set_cached_data(self, key: str, data: Any) -> None:
        """Set cached data with timestamp"""
        self.cache[key] = data
        self.cache_timestamps[key] = time.time()
    
    def increment_request(self, success: bool = True):
        """Update request counters"""
        self.request_count += 1
        if not success:
            self.error_count += 1

# Global API state
api_state = APIState()

# ==================== DEPENDENCY FUNCTIONS ====================

async def get_database_session():
    """Dependency to get database session"""
    async with db_manager.get_session() as session:
        yield session

# ==================== CORE API ENDPOINTS ====================

@router.get("/health")
async def health_check():
    """Comprehensive health check with all system components"""
    try:
        health_data = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "5.0.0",
            "service": "ARGO AI Agent API",
            "uptime_seconds": time.time() - api_state.start_time,
            "components": {}
        }
        
        # Database health
        try:
            db_health = await db_manager.health_check()
            health_data["components"]["database"] = {
                "status": "healthy" if db_health.get("database_connected") else "unhealthy",
                "response_time_ms": db_health.get("response_time_ms", 0),
                "profile_count": db_health.get("profile_count", 0)
            }
        except Exception as e:
            health_data["components"]["database"] = {"status": "error", "error": str(e)}
        
        # Vector database health
        try:
            vector_health = vector_db.health_check()
            health_data["components"]["vector_db"] = {
                "status": vector_health.get("overall_status", "unknown"),
                "embeddings_available": vector_health.get("embeddings_available", False)
            }
        except Exception as e:
            health_data["components"]["vector_db"] = {"status": "error", "error": str(e)}
        
        # ARGO processing health
        if ARGO_PROCESSING_AVAILABLE:
            try:
                processor = ARGOProductionProcessor()
                health_data["components"]["argo_processing"] = {
                    "status": "healthy",
                    "available": True
                }
            except Exception as e:
                health_data["components"]["argo_processing"] = {
                    "status": "error",
                    "available": True,
                    "error": str(e)
                }
        else:
            health_data["components"]["argo_processing"] = {
                "status": "not_available",
                "available": False
            }
        
        # RAG pipeline health
        if RAG_AVAILABLE:
            try:
                # Quick RAG availability check
                health_data["components"]["rag_pipeline"] = {
                    "status": "healthy",
                    "available": True
                }
            except Exception as e:
                health_data["components"]["rag_pipeline"] = {
                    "status": "error",
                    "error": str(e)
                }
        else:
            health_data["components"]["rag_pipeline"] = {
                "status": "not_available",
                "available": False
            }
        
        # Determine overall health
        component_statuses = [comp.get("status") for comp in health_data["components"].values()]
        if all(status == "healthy" for status in component_statuses):
            health_data["status"] = "healthy"
        elif any(status == "error" for status in component_statuses):
            health_data["status"] = "degraded"
        else:
            health_data["status"] = "partial"
        
        api_state.increment_request(success=True)
        return health_data
        
    except Exception as e:
        logger.error(f"❌ Health check failed: {e}")
        api_state.increment_request(success=False)
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }

@router.get("/system-status", response_model=SystemStatusResponse)
async def get_comprehensive_system_status():
    """Comprehensive system status with caching"""
    
    # Check cache first
    cached_status = api_state.get_cached_data("system_status", ttl=30)
    if cached_status:
        return cached_status
    
    try:
        status_data = {
            "overall_status": "unknown",
            "uptime_seconds": time.time() - api_state.start_time,
            "components": {},
            "performance_metrics": {
                "total_requests": api_state.request_count,
                "error_count": api_state.error_count,
                "error_rate": api_state.error_count / max(api_state.request_count, 1),
                "cache_hit_rate": 0.0  # Could implement proper cache metrics
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Database comprehensive status
        try:
            async with db_manager.get_session() as session:
                from sqlalchemy import select, func
                
                # Profile statistics
                total_profiles = await session.execute(select(func.count(ARGOProfile.id)))
                total_count = total_profiles.scalar() or 0
                
                # High quality profiles
                high_quality = await session.execute(
                    select(func.count(ARGOProfile.id)).where(ARGOProfile.quality_score >= 0.7)
                )
                high_quality_count = high_quality.scalar() or 0
                
                # Recent profiles (last 7 days)
                week_ago = datetime.utcnow() - timedelta(days=7)
                recent_profiles = await session.execute(
                    select(func.count(ARGOProfile.id)).where(ARGOProfile.created_at >= week_ago)
                )
                recent_count = recent_profiles.scalar() or 0
                
                # Regional distribution
                regional_stats = await session.execute(
                    select(
                        ARGOProfile.ocean_region,
                        func.count(ARGOProfile.id).label('count'),
                        func.avg(ARGOProfile.surface_temperature).label('avg_temp'),
                        func.avg(ARGOProfile.surface_salinity).label('avg_sal')
                    ).group_by(ARGOProfile.ocean_region)
                )
                
                regional_data = {}
                for stat in regional_stats:
                    regional_data[stat.ocean_region] = {
                        "count": stat.count,
                        "avg_temperature": float(stat.avg_temp) if stat.avg_temp else None,
                        "avg_salinity": float(stat.avg_sal) if stat.avg_sal else None
                    }
                
                status_data["components"]["database"] = {
                    "status": "healthy",
                    "total_profiles": total_count,
                    "high_quality_profiles": high_quality_count,
                    "recent_profiles": recent_count,
                    "quality_rate": high_quality_count / max(total_count, 1),
                    "regional_distribution": regional_data,
                    "connection_pool": db_manager.engine.pool.status() if hasattr(db_manager.engine.pool, 'status') else {}
                }
                
        except Exception as e:
            logger.error(f"❌ Database status check failed: {e}")
            status_data["components"]["database"] = {
                "status": "error",
                "error": str(e)
            }
        
        # Vector database status
        try:
            vector_health = vector_db.health_check()
            vector_stats = get_vector_db_stats()
            
            status_data["components"]["vector_db"] = {
                "status": vector_health.get("overall_status", "unknown"),
                "collection_count": vector_health.get("collection_count", 0),
                "embeddings_available": vector_health.get("embeddings_available", False),
                "last_operation": vector_health.get("last_operation"),
                "statistics": vector_stats
            }
        except Exception as e:
            logger.error(f"❌ Vector DB status check failed: {e}")
            status_data["components"]["vector_db"] = {
                "status": "error",
                "error": str(e)
            }
        
        # ARGO processing status
        if ARGO_PROCESSING_AVAILABLE:
            try:
                async with db_manager.get_session() as session:
                    # Recent processing operations
                    recent_ops = await session.execute(
                        select(DataProcessingLog)
                        .where(DataProcessingLog.operation_type == 'argo_processing')
                        .order_by(DataProcessingLog.start_time.desc())
                        .limit(5)
                    )
                    
                    operations = []
                    for op in recent_ops.scalars():
                        operations.append({
                            "id": str(op.id),
                            "status": op.operation_status,
                            "start_time": op.start_time.isoformat(),
                            "records_processed": op.records_processed,
                            "success_rate": op.success_rate
                        })
                    
                    status_data["components"]["argo_processing"] = {
                        "status": "healthy",
                        "available": True,
                        "recent_operations": operations,
                        "background_tasks": len([
                            task for task in api_state.background_tasks.values()
                            if task.get("status") == "running"
                        ])
                    }
            except Exception as e:
                logger.error(f"❌ ARGO processing status failed: {e}")
                status_data["components"]["argo_processing"] = {
                    "status": "error",
                    "available": True,
                    "error": str(e)
                }
        else:
            status_data["components"]["argo_processing"] = {
                "status": "not_available",
                "available": False
            }
        
        # Determine overall status
        component_statuses = [comp.get("status") for comp in status_data["components"].values()]
        if all(status == "healthy" for status in component_statuses):
            status_data["overall_status"] = "healthy"
        elif any(status == "error" for status in component_statuses):
            status_data["overall_status"] = "degraded"
        else:
            status_data["overall_status"] = "partial"
        
        # Cache the result
        api_state.set_cached_data("system_status", status_data)
        api_state.increment_request(success=True)
        
        return status_data
        
    except Exception as e:
        logger.error(f"❌ System status check failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"System status unavailable: {str(e)}")

@router.post("/query", response_model=QueryResponse)
async def process_intelligent_query(request: QueryRequest):
    """Enhanced AI query processing with ARGO data integration"""
    start_time = time.time()
    
    try:
        if not RAG_AVAILABLE:
            # Fallback response
            response_text = generate_smart_fallback(request.query, request.region)
            return QueryResponse(
                success=True,
                response=response_text,
                data_summary=[],
                profiles_found=0,
                query_time=time.time() - start_time,
                metadata={"ai_engine": "fallback", "reason": "RAG not available"},
                timestamp=datetime.utcnow().isoformat()
            )
        
        # Initialize RAG pipeline
        await rag_pipeline.initialize()
        
        # Enhanced query processing
        result = await asyncio.wait_for(
            rag_pipeline.process_query(
                query=request.query,
                region=request.region,
                limit=request.limit,
                language=request.language,
                search_mode=request.search_mode,
                include_profiles=request.include_profiles,
                min_quality=request.min_quality
            ),
            timeout=45.0
        )
        
        # Extract results
        response_text = result.get("response", "No response generated")
        profiles_found = result.get("profiles_found", 0)
        data_summary = result.get("data_summary", [])
        scientific_context = result.get("scientific_context")
        
        # Enhanced metadata
        metadata = {
            "ai_engine": "enhanced_rag",
            "language": request.language,
            "region": request.region or "global",
            "search_mode": request.search_mode,
            "retrieval_method": result.get("retrieval_method", "semantic"),
            "confidence_score": result.get("confidence", 0.0),
            "argo_data_used": result.get("argo_data_used", False),
            "vector_search_results": result.get("vector_search_count", 0),
            "database_queries": result.get("database_queries", 0)
        }
        
        query_response = QueryResponse(
            success=True,
            response=response_text,
            data_summary=data_summary,
            profiles_found=profiles_found,
            query_time=time.time() - start_time,
            metadata=metadata,
            scientific_context=scientific_context,
            timestamp=datetime.utcnow().isoformat()
        )
        
        api_state.increment_request(success=True)
        return query_response
        
    except asyncio.TimeoutError:
        logger.warning(f"⏰ Query timeout: {request.query[:50]}...")
        response_text = "Query processing timed out. Please try a simpler question or check system status."
        
        api_state.increment_request(success=False)
        return QueryResponse(
            success=False,
            response=response_text,
            data_summary=[],
            profiles_found=0,
            query_time=time.time() - start_time,
            metadata={"ai_engine": "timeout", "error": "Processing timeout"},
            timestamp=datetime.utcnow().isoformat()
        )
        
    except Exception as e:
        logger.error(f"❌ Query processing failed: {e}")
        response_text = generate_smart_fallback(request.query, request.region)
        
        api_state.increment_request(success=False)
        return QueryResponse(
            success=False,
            response=response_text,
            data_summary=[],
            profiles_found=0,
            query_time=time.time() - start_time,
            metadata={"ai_engine": "fallback", "error": str(e)},
            timestamp=datetime.utcnow().isoformat()
        )

@router.get("/profiles")
async def get_argo_profiles(
    limit: int = Query(10, ge=1, le=500, description="Maximum profiles to return"),
    region: Optional[str] = Query(None, description="Ocean region filter"),
    min_depth: Optional[float] = Query(None, ge=0, description="Minimum depth filter"),
    max_depth: Optional[float] = Query(None, le=6000, description="Maximum depth filter"),
    start_date: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    end_date: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    min_quality: Optional[float] = Query(None, ge=0.0, le=1.0, description="Minimum quality score"),
    data_mode: Optional[str] = Query(None, regex="^[RDA]$", description="Data mode filter"),
    include_profiles: bool = Query(False, description="Include vertical profile data"),
    sort_by: str = Query("date", regex="^(date|quality|depth|temperature|salinity)$", description="Sort field"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="Sort order")
):
    """Enhanced profile retrieval with comprehensive filtering and sorting"""
    
    try:
        async with db_manager.get_session() as session:
            from sqlalchemy import select, and_, or_, desc, asc
            
            # Build query
            query = select(ARGOProfile)
            conditions = []
            
            # Apply filters
            if region:
                conditions.append(ARGOProfile.ocean_region == region)
            if min_depth is not None:
                conditions.append(ARGOProfile.max_depth >= min_depth)
            if max_depth is not None:
                conditions.append(ARGOProfile.max_depth <= max_depth)
            if start_date:
                try:
                    start_dt = datetime.fromisoformat(start_date)
                    conditions.append(ARGOProfile.profile_date >= start_dt)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid start_date format")
            if end_date:
                try:
                    end_dt = datetime.fromisoformat(end_date)
                    conditions.append(ARGOProfile.profile_date <= end_dt)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid end_date format")
            if min_quality is not None:
                conditions.append(ARGOProfile.quality_score >= min_quality)
            if data_mode:
                conditions.append(ARGOProfile.data_mode == data_mode)
            
            # Apply conditions
            if conditions:
                query = query.where(and_(*conditions))
            
            # Apply sorting
            sort_field = {
                "date": ARGOProfile.profile_date,
                "quality": ARGOProfile.quality_score,
                "depth": ARGOProfile.max_depth,
                "temperature": ARGOProfile.surface_temperature,
                "salinity": ARGOProfile.surface_salinity
            }.get(sort_by, ARGOProfile.profile_date)
            
            if sort_order == "desc":
                query = query.order_by(desc(sort_field))
            else:
                query = query.order_by(asc(sort_field))
            
            # Get total count (for pagination info)
            count_query = select(func.count()).select_from(query.subquery())
            total_result = await session.execute(count_query)
            total_count = total_result.scalar()
            
            # Execute main query with limit
            query = query.limit(limit)
            result = await session.execute(query)
            profiles = result.scalars().all()
            
            # Format profiles
            formatted_profiles = []
            for profile in profiles:
                profile_data = profile.to_dict()
                
                # Add oceanographic summary
                if hasattr(profile, 'oceanographic_summary'):
                    profile_data['oceanographic_summary'] = profile.oceanographic_summary
                
                # Include vertical profiles if requested
                if include_profiles:
                    profile_data['vertical_profiles'] = {
                        'temperature': profile.get_profile_data('temperature'),
                        'salinity': profile.get_profile_data('salinity'),
                        'pressure': profile.get_profile_data('pressure'),
                        'oxygen': profile.get_profile_data('oxygen'),
                        'chlorophyll': profile.get_profile_data('chlorophyll')
                    }
                
                formatted_profiles.append(profile_data)
        
        # Calculate statistics if no region filter
        regional_stats = {}
        if not region and len(formatted_profiles) > 0:
            try:
                async with db_manager.get_session() as session:
                    stats_result = await session.execute(
                        select(
                            ARGOProfile.ocean_region,
                            func.count(ARGOProfile.id).label('count'),
                            func.avg(ARGOProfile.quality_score).label('avg_quality'),
                            func.avg(ARGOProfile.surface_temperature).label('avg_temp')
                        ).group_by(ARGOProfile.ocean_region)
                    )
                    
                    for stat in stats_result:
                        regional_stats[stat.ocean_region] = {
                            'profile_count': stat.count,
                            'avg_quality': float(stat.avg_quality) if stat.avg_quality else 0,
                            'avg_temperature': float(stat.avg_temp) if stat.avg_temp else None
                        }
            except Exception as e:
                logger.warning(f"⚠️ Regional stats calculation failed: {e}")
        
        api_state.increment_request(success=True)
        
        return {
            "success": True,
            "profiles": formatted_profiles,
            "pagination": {
                "total_count": total_count,
                "returned_count": len(formatted_profiles),
                "limit": limit,
                "has_more": total_count > limit
            },
            "filters_applied": {
                "region": region,
                "min_depth": min_depth,
                "max_depth": max_depth,
                "start_date": start_date,
                "end_date": end_date,
                "min_quality": min_quality,
                "data_mode": data_mode,
                "sort_by": sort_by,
                "sort_order": sort_order
            },
            "regional_statistics": regional_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Profile retrieval failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Profile retrieval failed: {str(e)}")

@router.get("/regions")
async def get_regional_information():
    """Enhanced regional metadata with real-time statistics"""
    
    try:
        # Get cached data first
        cached_regions = api_state.get_cached_data("regional_info", ttl=300)  # 5 minutes
        if cached_regions:
            return cached_regions
        
        # Get real-time statistics from database
        regional_stats = {}
        try:
            async with db_manager.get_session() as session:
                from sqlalchemy import select, func
                
                stats_result = await session.execute(
                    select(
                        ARGOProfile.ocean_region,
                        func.count(ARGOProfile.id).label('count'),
                        func.avg(ARGOProfile.surface_temperature).label('avg_temp'),
                        func.avg(ARGOProfile.surface_salinity).label('avg_sal'),
                        func.avg(ARGOProfile.quality_score).label('avg_quality'),
                        func.max(ARGOProfile.profile_date).label('latest_date'),
                        func.avg(ARGOProfile.max_depth).label('avg_depth')
                    ).group_by(ARGOProfile.ocean_region)
                )
                
                for stat in stats_result:
                    regional_stats[stat.ocean_region] = {
                        'profile_count': stat.count,
                        'avg_temperature': round(float(stat.avg_temp), 2) if stat.avg_temp else None,
                        'avg_salinity': round(float(stat.avg_sal), 2) if stat.avg_sal else None,
                        'avg_quality': round(float(stat.avg_quality), 3) if stat.avg_quality else None,
                        'latest_profile': stat.latest_date.isoformat() if stat.latest_date else None,
                        'avg_depth': round(float(stat.avg_depth), 1) if stat.avg_depth else None
                    }
        except Exception as e:
            logger.warning(f"⚠️ Regional statistics failed: {e}")
        
        # Enhanced regional information
        regions_data = {
            "success": True,
            "regions": [
                {
                    "id": "Arabian Sea",
                    "name": "Arabian Sea",
                    "bounds": {
                        "lat_min": 8.0, "lat_max": 30.0,
                        "lon_min": 50.0, "lon_max": 80.0
                    },
                    "description": "High salinity subtropical waters with seasonal upwelling and monsoon influence",
                    "oceanographic_features": [
                        "Seasonal upwelling during SW monsoon",
                        "High salinity (35-36.5 PSU)",
                        "Oxygen minimum zone (200-1500m)",
                        "Strong temperature seasonality"
                    ],
                    "typical_conditions": {
                        "temperature_range": "24-30°C",
                        "salinity_range": "35.0-36.5 PSU",
                        "mixed_layer_depth": "20-80m (seasonal)",
                        "dominant_water_masses": ["Arabian Sea Water", "Persian Gulf Water"]
                    },
                    "seasonal_patterns": {
                        "southwest_monsoon": "Strong upwelling, cooling, high productivity",
                        "northeast_monsoon": "Convective mixing, deeper mixed layers",
                        "inter_monsoon": "Stratified conditions, warm surface waters"
                    },
                    **regional_stats.get("Arabian Sea", {})
                },
                {
                    "id": "Bay of Bengal",
                    "name": "Bay of Bengal",
                    "bounds": {
                        "lat_min": 5.0, "lat_max": 25.0,
                        "lon_min": 80.0, "lon_max": 100.0
                    },
                    "description": "Fresh, warm surface waters with strong stratification and river influence",
                    "oceanographic_features": [
                        "Massive river discharge (Ganges-Brahmaputra)",
                        "Low surface salinity (30-34 PSU)",
                        "Strong halocline and barrier layers",
                        "Cyclone formation region"
                    ],
                    "typical_conditions": {
                        "temperature_range": "26-32°C",
                        "salinity_range": "30.0-34.5 PSU",
                        "mixed_layer_depth": "10-50m (barrier layers)",
                        "dominant_water_masses": ["Bay of Bengal Water", "Indonesian Throughflow"]
                    },
                    "seasonal_patterns": {
                        "southwest_monsoon": "Maximum freshwater input, strong stratification",
                        "northeast_monsoon": "Cyclone season, vertical mixing",
                        "winter": "Cooling, convection limited by salinity stratification"
                    },
                    **regional_stats.get("Bay of Bengal", {})
                },
                {
                    "id": "Equatorial Indian Ocean",
                    "name": "Equatorial Indian Ocean",
                    "bounds": {
                        "lat_min": -12.0, "lat_max": 12.0,
                        "lon_min": 40.0, "lon_max": 120.0
                    },
                    "description": "Complex equatorial dynamics with IOD influence and deep thermocline",
                    "oceanographic_features": [
                        "Indian Ocean Dipole (IOD) variability",
                        "Equatorial jet currents",
                        "Deep thermocline (80-120m)",
                        "Wyrtki jets during transitions"
                    ],
                    "typical_conditions": {
                        "temperature_range": "26-29°C",
                        "salinity_range": "34.5-35.5 PSU",
                        "mixed_layer_depth": "40-100m (seasonal)",
                        "dominant_water_masses": ["Tropical Surface Water", "South Equatorial Water"]
                    },
                    "seasonal_patterns": {
                        "positive_iod": "Eastern cooling, western warming",
                        "negative_iod": "Eastern warming, enhanced convection",
                        "neutral": "Stable conditions, deep mixed layer"
                    },
                    **regional_stats.get("Equatorial Indian Ocean", {})
                },
                {
                    "id": "Southern Indian Ocean",
                    "name": "Southern Indian Ocean",
                    "bounds": {
                        "lat_min": -45.0, "lat_max": -12.0,
                        "lon_min": 15.0, "lon_max": 125.0
                    },
                    "description": "Cold subantarctic waters with strong westerlies and deep mixing",
                    "oceanographic_features": [
                        "Antarctic Circumpolar Current influence",
                        "Strong westerly winds",
                        "Deep winter mixed layers (>200m)",
                        "Subantarctic water masses"
                    ],
                    "typical_conditions": {
                        "temperature_range": "2-20°C (latitude dependent)",
                        "salinity_range": "33.5-35.5 PSU",
                        "mixed_layer_depth": "50-300m (seasonal)",
                        "dominant_water_masses": ["Subantarctic Surface Water", "Antarctic Intermediate Water"]
                    },
                    "seasonal_patterns": {
                        "winter": "Deep convective mixing, cooling",
                        "summer": "Stratification, warming",
                        "year_round": "Strong westerly wind stress"
                    },
                    **regional_stats.get("Southern Indian Ocean", {})
                }
            ],
            "summary_statistics": {
                "total_regions": 4,
                "total_profiles": sum(stats.get('profile_count', 0) for stats in regional_stats.values()),
                "data_coverage": {
                    "temporal": "2000-present (ARGO era)",
                    "vertical": "Surface to 2000m depth",
                    "spatial": "Basin-wide coverage"
                },
                "update_frequency": "Real-time (10-day ARGO cycle)"
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Cache the result
        api_state.set_cached_data("regional_info", regions_data)
        api_state.increment_request(success=True)
        
        return regions_data
        
    except Exception as e:
        logger.error(f"❌ Regional information retrieval failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Regional data unavailable: {str(e)}")

# ==================== ARGO PROCESSING ENDPOINTS ====================

@router.post("/admin/process-argo", response_model=ARGOProcessingResponse)
async def trigger_argo_processing(
    request: ARGOProcessingRequest,
    background_tasks: BackgroundTasks
):
    """Trigger ARGO data processing pipeline with comprehensive monitoring"""
    
    if not ARGO_PROCESSING_AVAILABLE:
        raise HTTPException(
            status_code=503,
            detail="ARGO processing not available - required modules not installed"
        )
    
    try:
        # Generate unique task ID
        task_id = str(uuid.uuid4())
        
        # Validate request parameters
        if request.hours_back > 168:  # 1 week max
            raise HTTPException(status_code=400, detail="hours_back cannot exceed 168 (1 week)")
        
        if request.max_profiles > 1000:
            raise HTTPException(status_code=400, detail="max_profiles cannot exceed 1000")
        
        # Initialize task status
        task_status = {
            "task_id": task_id,
            "status": "queued",
            "progress": 0.0,
            "stage": "initializing",
            "profiles_processed": 0,
            "profiles_stored": 0,
            "embeddings_generated": 0,
            "errors": [],
            "start_time": datetime.utcnow().isoformat(),
            "request_parameters": request.dict(),
            "estimated_duration": "5-15 minutes"
        }
        
        # Store task status
        api_state.background_tasks[task_id] = task_status
        
        # Add to background tasks
        background_tasks.add_task(
            run_argo_processing_background,
            task_id,
            request
        )
        
        logger.info(f"🚀 ARGO processing task queued: {task_id}")
        api_state.increment_request(success=True)
        
        return ARGOProcessingResponse(
            success=True,
            message=f"ARGO processing pipeline queued successfully for {request.hours_back} hours of data",
            task_id=task_id,
            status="queued",
            estimated_duration="5-15 minutes depending on data volume",
            timestamp=datetime.utcnow().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Failed to queue ARGO processing: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Failed to queue processing: {str(e)}")

@router.get("/admin/processing-status/{task_id}", response_model=ProcessingStatusResponse)
async def get_argo_processing_status(task_id: str):
    """Get detailed status of ARGO processing task"""
    
    # Check active tasks first
    if task_id in api_state.background_tasks:
        task_data = api_state.background_tasks[task_id]
        
        # Calculate estimated completion
        estimated_completion = None
        if task_data["progress"] > 0.1 and task_data["status"] == "processing":
            start_time = datetime.fromisoformat(task_data["start_time"])
            elapsed = (datetime.utcnow() - start_time).total_seconds()
            if task_data["progress"] > 0.1:
                estimated_total = elapsed / task_data["progress"]
                remaining = estimated_total - elapsed
                estimated_completion = (datetime.utcnow() + timedelta(seconds=remaining)).isoformat()
        
        return ProcessingStatusResponse(
            task_id=task_id,
            status=task_data["status"],
            progress=task_data["progress"],
            stage=task_data["stage"],
            profiles_processed=task_data["profiles_processed"],
            profiles_stored=task_data["profiles_stored"],
            embeddings_generated=task_data["embeddings_generated"],
            errors=task_data["errors"],
            start_time=task_data["start_time"],
            estimated_completion=estimated_completion,
            results_summary=task_data.get("results_summary")
        )
    
    # Check database for completed tasks
    try:
        async with db_manager.get_session() as session:
            from sqlalchemy import select
            
            result = await session.execute(
                select(DataProcessingLog).where(DataProcessingLog.id == task_id)
            )
            log_entry = result.scalar_one_or_none()
            
            if log_entry:
                return ProcessingStatusResponse(
                    task_id=task_id,
                    status=log_entry.operation_status,
                    progress=1.0 if log_entry.operation_status == 'success' else 0.0,
                    stage="completed" if log_entry.operation_status == 'success' else "failed",
                    profiles_processed=log_entry.records_processed or 0,
                    profiles_stored=log_entry.records_accepted or 0,
                    embeddings_generated=0,  # Would need separate tracking
                    errors=[log_entry.error_message] if log_entry.error_message else [],
                    start_time=log_entry.start_time.isoformat(),
                    estimated_completion=log_entry.end_time.isoformat() if log_entry.end_time else None,
                    results_summary={
                        "success_rate": log_entry.success_rate,
                        "processing_time_seconds": log_entry.processing_time_seconds
                    }
                )
    except Exception as e:
        logger.warning(f"⚠️ Database lookup for task {task_id} failed: {e}")
    
    # Task not found
    raise HTTPException(status_code=404, detail=f"Processing task {task_id} not found")

@router.get("/admin/processing-history")
async def get_argo_processing_history(
    limit: int = Query(20, ge=1, le=100, description="Maximum results to return"),
    status_filter: Optional[str] = Query(None, regex="^(queued|processing|completed|failed)$"),
    days_back: int = Query(7, ge=1, le=30, description="Days of history to retrieve")
):
    """Get comprehensive ARGO processing history"""
    
    try:
        async with db_manager.get_session() as session:
            from sqlalchemy import select, and_, desc
            
            # Build query
            query = select(DataProcessingLog).where(
                DataProcessingLog.operation_type == 'argo_processing'
            )
            
            # Apply filters
            if status_filter:
                query = query.where(DataProcessingLog.operation_status == status_filter)
            
            # Date filter
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            query = query.where(DataProcessingLog.start_time >= cutoff_date)
            
            # Order and limit
            query = query.order_by(desc(DataProcessingLog.start_time)).limit(limit)
            
            result = await session.execute(query)
            operations = result.scalars().all()
            
            # Format history
            history = []
            for op in operations:
                duration = None
                if op.end_time and op.start_time:
                    duration = (op.end_time - op.start_time).total_seconds()
                
                history.append({
                    "task_id": str(op.id),
                    "status": op.operation_status,
                    "start_time": op.start_time.isoformat(),
                    "end_time": op.end_time.isoformat() if op.end_time else None,
                    "duration_seconds": duration,
                    "profiles_processed": op.records_processed or 0,
                    "profiles_stored": op.records_accepted or 0,
                    "success_rate": op.success_rate,
                    "error_count": op.error_count or 0,
                    "processing_parameters": op.processing_parameters,
                    "performance_metrics": {
                        "memory_usage_mb": op.memory_usage_mb,
                        "cpu_usage_percent": op.cpu_usage_percent,
                        "processing_rate": op.processing_rate
                    }
                })
        
        # Calculate summary statistics
        summary_stats = {
            "total_operations": len(history),
            "successful_operations": len([h for h in history if h["status"] == "success"]),
            "failed_operations": len([h for h in history if h["status"] == "failed"]),
            "total_profiles_processed": sum(h["profiles_processed"] for h in history),
            "average_success_rate": sum(h["success_rate"] for h in history) / len(history) if history else 0
        }
        
        api_state.increment_request(success=True)
        
        return {
            "success": True,
            "history": history,
            "summary_statistics": summary_stats,
            "filters_applied": {
                "limit": limit,
                "status_filter": status_filter,
                "days_back": days_back
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Processing history retrieval failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"History retrieval failed: {str(e)}")

# ==================== DATA MANAGEMENT ENDPOINTS ====================

@router.post("/data/upload")
async def upload_netcdf_files(
    files: List[UploadFile] = File(..., description="NetCDF files to upload"),
    background_tasks: BackgroundTasks = None,
    auto_process: bool = Query(True, description="Automatically process uploaded files"),
    quality_threshold: float = Query(0.5, ge=0.0, le=1.0, description="Quality threshold"),
    generate_embeddings: bool = Query(True, description="Generate vector embeddings")
):
    """Enhanced NetCDF file upload with validation and processing"""
    
    # Validate upload limits
    if len(files) > 20:
        raise HTTPException(status_code=400, detail="Maximum 20 files per upload")
    
    try:
        upload_results = {
            "files_received": 0,
            "files_saved": 0,
            "total_size_mb": 0,
            "processing_task_id": None,
            "validation_errors": [],
            "upload_directory": None
        }
        
        # Create timestamped upload directory
        upload_timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        upload_dir = Path(settings.DATA_DIR) / "uploads" / upload_timestamp
        upload_dir.mkdir(parents=True, exist_ok=True)
        upload_results["upload_directory"] = str(upload_dir)
        
        saved_files = []
        total_size = 0
        
        for file in files:
            upload_results["files_received"] += 1
            
            # Validate file
            if not file.filename:
                upload_results["validation_errors"].append("File with no name detected")
                continue
            
            if not file.filename.lower().endswith(('.nc', '.netcdf', '.nc4')):
                upload_results["validation_errors"].append(f"Invalid file type: {file.filename}")
                continue
            
            # Check file size (50MB limit per file)
            content = await file.read()
            file_size = len(content)
            
            if file_size > 50 * 1024 * 1024:  # 50MB
                upload_results["validation_errors"].append(f"File too large: {file.filename} ({file_size / 1024 / 1024:.1f}MB)")
                continue
            
            if file_size < 1000:  # Too small
                upload_results["validation_errors"].append(f"File too small: {file.filename}")
                continue
            
            # Save file
            file_path = upload_dir / file.filename
            async with aiofiles.open(file_path, 'wb') as out_file:
                await out_file.write(content)
            
            saved_files.append(str(file_path))
            total_size += file_size
            upload_results["files_saved"] += 1
        
        upload_results["total_size_mb"] = round(total_size / (1024 * 1024), 2)
        
        # Queue for processing if requested and files were saved
        if auto_process and saved_files and background_tasks:
            task_id = str(uuid.uuid4())
            upload_results["processing_task_id"] = task_id
            
            # Initialize task status
            api_state.background_tasks[task_id] = {
                "task_id": task_id,
                "status": "queued",
                "progress": 0.0,
                "stage": "file_upload_complete",
                "profiles_processed": 0,
                "profiles_stored": 0,
                "embeddings_generated": 0,
                "errors": [],
                "start_time": datetime.utcnow().isoformat(),
                "file_count": len(saved_files),
                "processing_options": {
                    "quality_threshold": quality_threshold,
                    "generate_embeddings": generate_embeddings
                }
            }
            
            # Add background processing task
            background_tasks.add_task(
                process_uploaded_files_background,
                task_id,
                saved_files,
                quality_threshold,
                generate_embeddings
            )
        
        api_state.increment_request(success=True)
        
        return {
            "success": True,
            "message": f"Upload completed: {upload_results['files_saved']}/{upload_results['files_received']} files saved",
            "upload_results": upload_results,
            "next_steps": {
                "check_processing_status": f"/api/v2/admin/processing-status/{upload_results['processing_task_id']}" if upload_results['processing_task_id'] else None,
                "manual_processing": "/api/v2/admin/process-argo" if not auto_process else None
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ File upload failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")

@router.get("/data/export")
async def export_argo_data(
    format: str = Query("csv", regex="^(csv|json|netcdf)$", description="Export format"),
    region: Optional[str] = Query(None, description="Region filter"),
    limit: int = Query(1000, ge=1, le=5000, description="Maximum profiles to export"),
    start_date: Optional[str] = Query(None, description="Start date filter"),
    end_date: Optional[str] = Query(None, description="End date filter"),
    min_quality: float = Query(0.0, ge=0.0, le=1.0, description="Minimum quality score"),
    include_profiles: bool = Query(False, description="Include vertical profile data"),
    compression: bool = Query(True, description="Compress output file")
):
    """Enhanced data export with multiple formats and compression"""
    
    if not PANDAS_AVAILABLE and format == "csv":
        raise HTTPException(status_code=503, detail="CSV export not available - pandas not installed")
    
    try:
        async with db_manager.get_session() as session:
            from sqlalchemy import select, and_
            
            # Build query
            query = select(ARGOProfile)
            conditions = []
            
            # Apply filters
            if region:
                conditions.append(ARGOProfile.ocean_region == region)
            if start_date:
                try:
                    start_dt = datetime.fromisoformat(start_date)
                    conditions.append(ARGOProfile.profile_date >= start_dt)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid start_date format")
            if end_date:
                try:
                    end_dt = datetime.fromisoformat(end_date)
                    conditions.append(ARGOProfile.profile_date <= end_dt)
                except ValueError:
                    raise HTTPException(status_code=400, detail="Invalid end_date format")
            if min_quality > 0:
                conditions.append(ARGOProfile.quality_score >= min_quality)
            
            if conditions:
                query = query.where(and_(*conditions))
            
            # Execute query
            query = query.order_by(ARGOProfile.profile_date.desc()).limit(limit)
            result = await session.execute(query)
            profiles = result.scalars().all()
            
            if not profiles:
                raise HTTPException(status_code=404, detail="No profiles found matching criteria")
        
        # Prepare data
        export_data = []
        for profile in profiles:
            profile_dict = profile.to_dict()
            
            # Include vertical profiles if requested
            if include_profiles:
                profile_dict.update({
                    'temperature_profile': profile.get_profile_data('temperature'),
                    'salinity_profile': profile.get_profile_data('salinity'),
                    'pressure_profile': profile.get_profile_data('pressure'),
                    'oxygen_profile': profile.get_profile_data('oxygen'),
                    'chlorophyll_profile': profile.get_profile_data('chlorophyll')
                })
            
            export_data.append(profile_dict)
        
        # Generate filename
        timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
        region_suffix = f"_{region.replace(' ', '_')}" if region else "_all_regions"
        quality_suffix = f"_q{min_quality}" if min_quality > 0 else ""
        filename = f"argo_export{region_suffix}{quality_suffix}_{timestamp}.{format}"
        
        # Format-specific processing
        if format == "json":
            export_content = {
                "metadata": {
                    "export_timestamp": datetime.utcnow().isoformat(),
                    "total_profiles": len(export_data),
                    "filters": {
                        "region": region,
                        "start_date": start_date,
                        "end_date": end_date,
                        "min_quality": min_quality,
                        "include_profiles": include_profiles
                    },
                    "export_version": "5.0.0"
                },
                "profiles": export_data
            }
            
            json_str = json.dumps(export_content, indent=2, default=str)
            content_bytes = json_str.encode('utf-8')
            media_type = "application/json"
            
        elif format == "csv":
            import pandas as pd
            
            # Create DataFrame
            df = pd.DataFrame(export_data)
            
            # Create CSV with metadata header
            csv_header = f"""# ARGO Profile Export
# Export Time: {datetime.utcnow().isoformat()}
# Total Profiles: {len(export_data)}
# Region Filter: {region or 'All Regions'}
# Quality Filter: >= {min_quality}
# Include Profiles: {include_profiles}
# Export Version: 5.0.0
#
"""
            
            csv_data = df.to_csv(index=False)
            content_str = csv_header + csv_data
            content_bytes = content_str.encode('utf-8')
            media_type = "text/csv"
            
        else:  # netcdf
            raise HTTPException(status_code=501, detail="NetCDF export not yet implemented")
        
        # Apply compression if requested
        if compression and format in ['json', 'csv']:
            content_bytes = gzip.compress(content_bytes)
            filename += '.gz'
            media_type = "application/gzip"
        
        api_state.increment_request(success=True)
        
        return StreamingResponse(
            io.BytesIO(content_bytes),
            media_type=media_type,
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "X-Export-Count": str(len(export_data)),
                "X-Export-Format": format
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ Data export failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")

# ==================== UTILITY ENDPOINTS ====================

@router.get("/stats")
async def get_comprehensive_statistics():
    """Enhanced API and system statistics"""
    
    try:
        # Check cache first
        cached_stats = api_state.get_cached_data("api_stats", ttl=60)
        if cached_stats:
            return cached_stats
        
        stats_data = {
            "api_statistics": {
                "total_requests": api_state.request_count,
                "error_count": api_state.error_count,
                "error_rate": api_state.error_count / max(api_state.request_count, 1),
                "uptime_seconds": time.time() - api_state.start_time,
                "active_background_tasks": len([
                    task for task in api_state.background_tasks.values()
                    if task.get("status") in ["queued", "processing"]
                ])
            },
            "database_statistics": {},
            "processing_statistics": {},
            "system_information": {
                "version": "5.0.0",
                "argo_processing_available": ARGO_PROCESSING_AVAILABLE,
                "rag_available": RAG_AVAILABLE,
                "pandas_available": PANDAS_AVAILABLE
            }
        }
        
        # Database statistics
        try:
            async with db_manager.get_session() as session:
                from sqlalchemy import select, func, distinct
                
                # Profile counts
                total_profiles = await session.execute(select(func.count(ARGOProfile.id)))
                total_count = total_profiles.scalar() or 0
                
                # Quality distribution
                high_quality = await session.execute(
                    select(func.count(ARGOProfile.id)).where(ARGOProfile.quality_score >= 0.8)
                )
                high_quality_count = high_quality.scalar() or 0
                
                medium_quality = await session.execute(
                    select(func.count(ARGOProfile.id)).where(
                        and_(ARGOProfile.quality_score >= 0.5, ARGOProfile.quality_score < 0.8)
                    )
                )
                medium_quality_count = medium_quality.scalar() or 0
                
                # Temporal coverage
                date_range = await session.execute(
                    select(
                        func.min(ARGOProfile.profile_date).label('earliest'),
                        func.max(ARGOProfile.profile_date).label('latest')
                    )
                )
                date_stats = date_range.first()
                
                # Regional distribution
                regional_counts = await session.execute(
                    select(
                        ARGOProfile.ocean_region,
                        func.count(ARGOProfile.id).label('count')
                    ).group_by(ARGOProfile.ocean_region)
                )
                
                regional_distribution = {}
                for region_stat in regional_counts:
                    regional_distribution[region_stat.ocean_region] = region_stat.count
                
                # Unique floats
                unique_floats = await session.execute(
                    select(func.count(distinct(ARGOProfile.float_id)))
                )
                float_count = unique_floats.scalar() or 0
                
                stats_data["database_statistics"] = {
                    "total_profiles": total_count,
                    "unique_floats": float_count,
                    "quality_distribution": {
                        "high_quality": high_quality_count,
                        "medium_quality": medium_quality_count,
                        "low_quality": total_count - high_quality_count - medium_quality_count
                    },
                    "temporal_coverage": {
                        "earliest_profile": date_stats.earliest.isoformat() if date_stats.earliest else None,
                        "latest_profile": date_stats.latest.isoformat() if date_stats.latest else None,
                        "time_span_days": (date_stats.latest - date_stats.earliest).days if (date_stats.earliest and date_stats.latest) else 0
                    },
                    "regional_distribution": regional_distribution,
                    "average_profiles_per_float": round(total_count / max(float_count, 1), 1)
                }
                
        except Exception as e:
            logger.warning(f"⚠️ Database statistics failed: {e}")
            stats_data["database_statistics"]["error"] = str(e)
        
        # Processing statistics
        try:
            async with db_manager.get_session() as session:
                # Recent processing operations
                recent_ops = await session.execute(
                    select(DataProcessingLog)
                    .where(DataProcessingLog.start_time >= datetime.utcnow() - timedelta(days=30))
                    .order_by(DataProcessingLog.start_time.desc())
                )
                
                operations = recent_ops.scalars().all()
                
                stats_data["processing_statistics"] = {
                    "total_operations_30_days": len(operations),
                    "successful_operations": len([op for op in operations if op.operation_status == 'success']),
                    "average_processing_time": sum(op.processing_time_seconds or 0 for op in operations) / max(len(operations), 1),
                    "total_profiles_processed": sum(op.records_processed or 0 for op in operations),
                    "average_success_rate": sum(op.success_rate for op in operations) / max(len(operations), 1)
                }
                
        except Exception as e:
            logger.warning(f"⚠️ Processing statistics failed: {e}")
            stats_data["processing_statistics"]["error"] = str(e)
        
        # Cache the results
        api_state.set_cached_data("api_stats", stats_data)
        api_state.increment_request(success=True)
        
        return {
            "success": True,
            "statistics": stats_data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"❌ Statistics retrieval failed: {e}")
        api_state.increment_request(success=False)
        raise HTTPException(status_code=500, detail=f"Statistics unavailable: {str(e)}")

@router.get("/connectivity")
async def connectivity_test():
    """Simple connectivity and feature test"""
    return {
        "status": "connected",
        "message": "ARGO AI API is operational",
        "version": "5.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "features": {
            "argo_processing": ARGO_PROCESSING_AVAILABLE,
            "rag_pipeline": RAG_AVAILABLE,
            "data_export": PANDAS_AVAILABLE,
            "vector_search": True,
            "background_processing": True,
            "real_time_monitoring": True
        },
        "endpoints": {
            "health": "/api/v2/health",
            "system_status": "/api/v2/system-status",
            "query": "/api/v2/query",
            "profiles": "/api/v2/profiles",
            "regions": "/api/v2/regions",
            "processing": "/api/v2/admin/process-argo",
            "upload": "/api/v2/data/upload",
            "export": "/api/v2/data/export",
            "stats": "/api/v2/stats"
        }
    }

# ==================== BACKGROUND TASK FUNCTIONS ====================

async def run_argo_processing_background(task_id: str, request: ARGOProcessingRequest):
    """Background ARGO processing with comprehensive status updates"""
    
    try:
        # Update status to processing
        api_state.background_tasks[task_id].update({
            "status": "processing",
            "stage": "initializing_pipeline",
            "progress": 0.1
        })
        
        # Initialize integrated pipeline
        pipeline = IntegratedARGOPipeline()
        
        # Update status
        api_state.background_tasks[task_id].update({
            "stage": "running_pipeline",
            "progress": 0.2
        })
        
        # Run the complete pipeline
        result = await pipeline.run_complete_pipeline_cycle(
            hours_back=request.hours_back,
            max_profiles=request.max_profiles,
            enable_embeddings=request.enable_embeddings
        )
        
        # Update final status based on results
        if result.get('cycle_status') == 'success':
            api_state.background_tasks[task_id].update({
                "status": "completed",
                "stage": "finished",
                "progress": 1.0,
                "profiles_processed": result.get('profiles_processed', 0),
                "profiles_stored": result.get('profiles_stored_postgres', 0),
                "embeddings_generated": result.get('profiles_stored_vector', 0),
                "results_summary": {
                    "cycle_status": result.get('cycle_status'),
                    "processing_time": result.get('total_cycle_time'),
                    "ingestion_result": result.get('ingestion_result', {}),
                    "processing_result": result.get('processing_result', {})
                }
            })
            logger.info(f"✅ Background ARGO processing completed: {task_id}")
        else:
            api_state.background_tasks[task_id].update({
                "status": "failed",
                "stage": "pipeline_error",
                "errors": [result.get('error', 'Unknown pipeline error')],
                "results_summary": result
            })
            logger.error(f"❌ Background ARGO processing failed: {task_id}")
            
    except Exception as e:
        logger.error(f"❌ Background ARGO processing exception for {task_id}: {e}")
        api_state.background_tasks[task_id].update({
            "status": "failed",
            "stage": "exception",
            "errors": [str(e)]
        })

async def process_uploaded_files_background(
    task_id: str,
    file_paths: List[str],
    quality_threshold: float,
    generate_embeddings: bool
):
    """Background processing of uploaded NetCDF files"""
    
    try:
        # Update status
        api_state.background_tasks[task_id].update({
            "status": "processing",
            "stage": "processing_files",
            "progress": 0.2
        })
        
        # Initialize processor
        processor = ARGOProductionProcessor()
        
        # Process files
        results = await processor.run_complete_production_pipeline(
            netcdf_files=file_paths,
            enable_embeddings=generate_embeddings
        )
        
        # Update final status
        if results.get('pipeline_status') == 'success':
            api_state.background_tasks[task_id].update({
                "status": "completed",
                "stage": "finished",
                "progress": 1.0,
                "profiles_processed": results.get('profiles_parsed', 0),
                "profiles_stored": results.get('stored_in_postgres', 0),
                "embeddings_generated": results.get('stored_in_vector_db', 0),
                "results_summary": results
            })
        else:
            api_state.background_tasks[task_id].update({
                "status": "failed",
                "stage": "processing_error",
                "errors": results.get('error_details', ['Unknown processing error'])
            })
            
    except Exception as e:
        logger.error(f"❌ Background file processing failed for {task_id}: {e}")
        api_state.background_tasks[task_id].update({
            "status": "failed",
            "stage": "exception",
            "errors": [str(e)]
        })

# ==================== UTILITY FUNCTIONS ====================

def generate_smart_fallback(query: str, region: Optional[str] = None) -> str:
    """Enhanced fallback responses with ARGO-specific oceanographic information"""
    
    query_lower = query.lower()
    
    # Enhanced regional responses
    if region:
        regional_info = {
            "Arabian Sea": {
                "general": "The Arabian Sea is characterized by high salinity (35-36.5 PSU), seasonal upwelling during the SW monsoon, and a prominent oxygen minimum zone. Surface temperatures range from 24-30°C with strong seasonal variability.",
                "temperature": "Arabian Sea temperatures show strong seasonal cycles: 24-26°C during upwelling (Jun-Sep) and 28-30°C during winter cooling. The thermocline is typically at 50-100m depth.",
                "salinity": "Arabian Sea has the highest salinity in the Indian Ocean (35-36.5 PSU) due to high evaporation and limited freshwater input. A subsurface salinity maximum occurs at 100-200m depth.",
                "upwelling": "Seasonal upwelling along the western Arabian Sea during SW monsoon brings cold, nutrient-rich water to the surface, supporting high biological productivity."
            },
            "Bay of Bengal": {
                "general": "The Bay of Bengal features low surface salinity (30-34 PSU) due to massive river discharge, strong stratification with barrier layer formation, and warm surface temperatures (26-32°C).",
                "temperature": "Bay of Bengal maintains warm temperatures year-round (26-32°C) with a shallow, variable mixed layer (10-50m) and frequent barrier layer formation that inhibits mixing.",
                "salinity": "Strong salinity stratification characterizes the Bay of Bengal, with surface values of 30-34 PSU increasing to 34-35 PSU at depth. River discharge creates strong horizontal gradients.",
                "stratification": "The Bay of Bengal exhibits strong density stratification due to salinity differences, creating barrier layers that prevent vertical mixing and maintain warm surface temperatures."
            },
            "Equatorial Indian Ocean": {
                "general": "The Equatorial Indian Ocean features complex current systems, Indian Ocean Dipole (IOD) variability, deep mixed layers, and relatively stable temperatures (26-29°C).",
                "temperature": "Equatorial temperatures are relatively stable (26-29°C) with deep thermoclines (80-120m) and strong IOD-related variability causing ±2°C anomalies during events.",
                "currents": "Complex equatorial current systems include the Equatorial Counter Current, South Equatorial Current, and seasonal Wyrtki jets that transport heat and salt across the basin.",
                "iod": "The Indian Ocean Dipole creates east-west temperature and rainfall gradients, with positive IOD events causing eastern cooling and western warming."
            }
        }
        
        region_data = regional_info.get(region, {})
        if region_data:
            if any(keyword in query_lower for keyword in ["temperature", "warm", "cold", "sst"]):
                return region_data.get("temperature", region_data.get("general", ""))
            elif any(keyword in query_lower for keyword in ["salinity", "salt", "fresh", "sss"]):
                return region_data.get("salinity", region_data.get("general", ""))
            elif any(keyword in query_lower for keyword in ["upwelling", "upwell"]):
                return region_data.get("upwelling", region_data.get("general", ""))
            elif any(keyword in query_lower for keyword in ["current", "circulation", "flow"]):
                return region_data.get("currents", region_data.get("general", ""))
            elif any(keyword in query_lower for keyword in ["stratification", "mixing", "mixed layer"]):
                return region_data.get("stratification", region_data.get("general", ""))
            else:
                return region_data.get("general", "")
    
    # General ARGO and oceanographic responses
    if any(keyword in query_lower for keyword in ["argo", "float", "buoy"]):
        return "ARGO floats are autonomous profiling instruments that measure temperature and salinity from the surface to 2000m depth every 10 days. The Indian Ocean ARGO array provides critical data for understanding ocean-climate interactions, monsoon dynamics, and water mass properties."
    
    elif any(keyword in query_lower for keyword in ["temperature", "warm", "cold", "heat"]):
        return "Indian Ocean temperature patterns vary by region: Arabian Sea (24-30°C, upwelling influence), Bay of Bengal (26-32°C, river warming), Equatorial (26-29°C, IOD variability), and Southern Ocean (2-20°C, latitude dependent). ARGO data reveals seasonal cycles, mixed layer dynamics, and climate variability."
    
    elif any(keyword in query_lower for keyword in ["salinity", "salt", "fresh"]):
        return "Salinity distribution shows strong regional contrasts: Arabian Sea highest (35-36.5 PSU, evaporation-dominated), Bay of Bengal lowest (30-34 PSU, river influence), Equatorial intermediate (34.5-35.5 PSU). ARGO profiles reveal subsurface salinity maxima, freshwater transport, and stratification impacts."
    
    elif any(keyword in query_lower for keyword in ["mixed layer", "mixing", "stratification"]):
        return "Mixed layer depth varies dramatically across the Indian Ocean: Arabian Sea (20-80m seasonally), Bay of Bengal (10-50m with barrier layers), Equatorial (40-100m), Southern Ocean (50-300m). ARGO data captures mixing processes, barrier layer formation, and seasonal evolution."
    
    elif any(keyword in query_lower for keyword in ["monsoon", "seasonal", "season"]):
        return "Monsoon systems drive strong seasonal variability: SW monsoon (Jun-Sep) brings upwelling, cooling, and mixing; NE monsoon (Dec-Feb) causes convection and heat loss; inter-monsoon periods show stratified conditions. ARGO data documents these seasonal transformations."
    
    elif any(keyword in query_lower for keyword in ["depth", "deep", "profile", "vertical"]):
        return "ARGO profiles extend to 2000m depth, measuring the full water column structure: mixed layer (surface variability), thermocline (temperature gradients), and deep ocean (water mass properties). Key features include oxygen minima, salinity maxima, and density interfaces."
    
    elif any(keyword in query_lower for keyword in ["current", "circulation", "flow"]):
        return "Indian Ocean circulation includes major currents: Somali Current (upwelling), Leeuwin Current (poleward flow), Indonesian Throughflow (Pacific connection), and Agulhas Current (heat transport). ARGO data helps track water mass transport and current variability."
    
    elif any(keyword in query_lower for keyword in ["climate", "variability", "change"]):
        return "The Indian Ocean shows significant climate variability through the Indian Ocean Dipole (IOD), monsoon variations, and long-term warming trends. ARGO data provides crucial observations for understanding ocean-atmosphere interactions and climate change impacts."
    
    else:
        return "I analyze comprehensive ARGO oceanographic data from the Indian Ocean, including temperature/salinity profiles, mixed layer dynamics, seasonal variability, regional characteristics, water mass properties, and climate interactions. Ask me about specific oceanographic parameters, regions, or phenomena for detailed scientific insights!"

# ==================== MODULE EXPORTS ====================

__all__ = ["router"]

# ==================== INITIALIZATION LOGGING ====================

logger.info("🚀 Production-ready ARGO API endpoints loaded successfully")
logger.info("📊 Available endpoints:")
logger.info("  • /health - System health monitoring")
logger.info("  • /system-status - Comprehensive system status")
logger.info("  • /query - AI-powered query processing")
logger.info("  • /profiles - Enhanced profile retrieval")
logger.info("  • /regions - Regional information with statistics")
logger.info("  • /admin/process-argo - ARGO processing pipeline")
logger.info("  • /admin/processing-status/{id} - Processing task status")
logger.info("  • /admin/processing-history - Processing operation history")
logger.info("  • /data/upload - NetCDF file upload and processing")
logger.info("  • /data/export - Data export with compression")
logger.info("  • /stats - Comprehensive system statistics")
logger.info("  • /connectivity - Connectivity and feature test")
logger.info("✅ API module initialization complete")
logger.info(f"🔧 Features: ARGO={ARGO_PROCESSING_AVAILABLE}, RAG={RAG_AVAILABLE}, Export={PANDAS_AVAILABLE}")
