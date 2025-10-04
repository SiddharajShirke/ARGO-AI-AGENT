"""
app/data/integrated_argo_pipeline.py - PRODUCTION-READY INTEGRATED ARGO PIPELINE
🔗 Complete integration: Real-time ingestion + Production processing + Database storage + Vector embeddings
🐳 Docker-compatible with async operations and comprehensive error handling
🌊 Full NetCDF processing with quality control and oceanographic validation
🏆 Competition-ready with real-time monitoring, metrics, and comprehensive logging
"""

import asyncio
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple, Union
from pathlib import Path
import json
import aiofiles
from contextlib import asynccontextmanager

# Core imports with error handling
try:
    from app.core.config import settings, get_argo_config
    from app.core.database import db_manager, ARGOProfile, DataProcessingLog, SystemHealth
    from app.core.vector_db import vector_db, add_profiles_to_vector_db, initialize_vector_db
except ImportError as e:
    logging.error(f"❌ Critical core imports failed: {e}")
    raise

# ARGO component imports with graceful degradation
try:
    from app.data.production_processor import ARGOProductionProcessor
    PRODUCTION_PROCESSOR_AVAILABLE = True
except ImportError:
    logging.warning("⚠️ Production processor not available")
    PRODUCTION_PROCESSOR_AVAILABLE = False

# Optional ingester import
try:
    from app.data.real_time_argo_ingester import RealTimeARGOIngester
    REAL_TIME_INGESTER_AVAILABLE = True
except ImportError:
    logging.warning("⚠️ Real-time ingester not available - using fallback")
    REAL_TIME_INGESTER_AVAILABLE = False

logger = logging.getLogger("INTEGRATED-ARGO-PIPELINE")

# ==================== PIPELINE STATE MANAGEMENT ====================

class PipelineState:
    """Comprehensive pipeline state management"""
    
    def __init__(self):
        self.pipeline_stats = {
            'total_runs': 0,
            'successful_runs': 0,
            'failed_runs': 0,
            'total_files_downloaded': 0,
            'total_profiles_processed': 0,
            'total_profiles_stored': 0,
            'total_embeddings_generated': 0,
            'last_run_time': None,
            'average_processing_time': 0.0,
            'total_processing_time': 0.0,
            'last_error': None,
            'consecutive_failures': 0
        }
        
        self.active_tasks = {}
        self.performance_history = []
        self.error_history = []
        
    def update_stats(self, cycle_result: Dict[str, Any]):
        """Update pipeline statistics after cycle completion"""
        self.pipeline_stats['total_runs'] += 1
        
        if cycle_result.get('cycle_status') == 'success':
            self.pipeline_stats['successful_runs'] += 1
            self.pipeline_stats['consecutive_failures'] = 0
        else:
            self.pipeline_stats['failed_runs'] += 1
            self.pipeline_stats['consecutive_failures'] += 1
            self.pipeline_stats['last_error'] = cycle_result.get('error', 'Unknown error')
        
        # Update counters
        self.pipeline_stats['total_files_downloaded'] += cycle_result.get('files_downloaded', 0)
        self.pipeline_stats['total_profiles_processed'] += cycle_result.get('profiles_processed', 0)
        self.pipeline_stats['total_profiles_stored'] += cycle_result.get('profiles_stored_postgres', 0)
        self.pipeline_stats['total_embeddings_generated'] += cycle_result.get('profiles_stored_vector', 0)
        
        # Update timing
        cycle_time = cycle_result.get('total_cycle_time', 0)
        self.pipeline_stats['total_processing_time'] += cycle_time
        self.pipeline_stats['last_run_time'] = datetime.utcnow().isoformat()
        
        if self.pipeline_stats['total_runs'] > 0:
            self.pipeline_stats['average_processing_time'] = (
                self.pipeline_stats['total_processing_time'] / self.pipeline_stats['total_runs']
            )
        
        # Store performance history (keep last 100 runs)
        self.performance_history.append({
            'timestamp': datetime.utcnow().isoformat(),
            'cycle_time': cycle_time,
            'profiles_processed': cycle_result.get('profiles_processed', 0),
            'status': cycle_result.get('cycle_status', 'unknown'),
            'success_rate': cycle_result.get('success_rate', 0.0)
        })
        
        if len(self.performance_history) > 100:
            self.performance_history.pop(0)
    
    def add_error(self, error: str, stage: str = 'unknown'):
        """Add error to history"""
        error_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'error': error,
            'stage': stage
        }
        self.error_history.append(error_entry)
        
        # Keep only last 50 errors
        if len(self.error_history) > 50:
            self.error_history.pop(0)
    
    def get_health_status(self) -> str:
        """Get overall pipeline health status"""
        if self.pipeline_stats['total_runs'] == 0:
            return 'unknown'
        
        success_rate = self.pipeline_stats['successful_runs'] / self.pipeline_stats['total_runs']
        
        if self.pipeline_stats['consecutive_failures'] >= 3:
            return 'critical'
        elif success_rate < 0.5:
            return 'degraded'
        elif success_rate >= 0.8:
            return 'healthy'
        else:
            return 'warning'

# ==================== MAIN INTEGRATED PIPELINE CLASS ====================

class IntegratedARGOPipeline:
    """
    🏆 PRODUCTION-READY INTEGRATED ARGO PIPELINE
    Complete end-to-end data processing with monitoring and error handling
    """
    
    def __init__(self):
        self.pipeline_state = PipelineState()
        self.config = get_argo_config()
        
        # Initialize components
        self.processor = None
        self.ingester = None
        
        # Runtime configuration
        self.max_concurrent_operations = 3
        self.default_timeout = 1800  # 30 minutes
        
        logger.info("🌊 Integrated ARGO Pipeline initialized")
        logger.info(f"🔧 Components: Processor={PRODUCTION_PROCESSOR_AVAILABLE}, Ingester={REAL_TIME_INGESTER_AVAILABLE}")
    
    async def __aenter__(self):
        """Async context manager entry"""
        await self._initialize_components()
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        await self._cleanup_components()
    
    async def _initialize_components(self):
        """Initialize pipeline components"""
        try:
            # Initialize processor
            if PRODUCTION_PROCESSOR_AVAILABLE:
                self.processor = ARGOProductionProcessor()
                logger.info("✅ Production processor initialized")
            
            # Initialize ingester
            if REAL_TIME_INGESTER_AVAILABLE:
                self.ingester = RealTimeARGOIngester()
                logger.info("✅ Real-time ingester initialized")
            
            # Initialize databases
            await self._verify_database_connections()
            
        except Exception as e:
            logger.error(f"❌ Component initialization failed: {e}")
            raise
    
    async def _cleanup_components(self):
        """Cleanup pipeline components"""
        try:
            # Cleanup any active tasks
            for task_id, task_info in self.pipeline_state.active_tasks.items():
                if 'task' in task_info and not task_info['task'].done():
                    task_info['task'].cancel()
                    logger.info(f"🧹 Cancelled active task: {task_id}")
            
            logger.info("✅ Pipeline cleanup completed")
            
        except Exception as e:
            logger.warning(f"⚠️ Pipeline cleanup warning: {e}")
    
    async def _verify_database_connections(self):
        """Verify all database connections are working"""
        try:
            # Check PostgreSQL
            db_health = await db_manager.health_check()
            if not db_health.get("database_connected"):
                raise RuntimeError("PostgreSQL connection failed")
            
            # Check Vector DB
            vector_health = vector_db.health_check()
            if vector_health.get("overall_status") != "healthy":
                logger.warning("⚠️ Vector database connection degraded")
            
            logger.info("✅ Database connections verified")
            
        except Exception as e:
            logger.error(f"❌ Database verification failed: {e}")
            raise
    
    async def run_complete_pipeline_cycle(
        self,
        hours_back: int = 24,
        max_profiles: int = 100,
        enable_embeddings: bool = True,
        cleanup_temp_files: bool = True,
        force_reprocess: bool = False,
        quality_threshold: float = 0.5
    ) -> Dict[str, Any]:
        """
        🚀 COMPLETE INTEGRATED PIPELINE CYCLE
        
        Args:
            hours_back: Hours of historical data to process
            max_profiles: Maximum number of profiles to process
            enable_embeddings: Generate vector embeddings
            cleanup_temp_files: Clean up temporary files after processing
            force_reprocess: Force reprocessing of existing data
            quality_threshold: Minimum quality score for acceptance
            
        Returns:
            Comprehensive cycle results with detailed metrics
        """
        
        cycle_id = str(uuid.uuid4())
        cycle_start_time = time.time()
        
        # Initialize cycle result structure
        cycle_result = {
            'cycle_id': cycle_id,
            'cycle_status': 'unknown',
            'start_time': datetime.utcnow().isoformat(),
            'end_time': None,
            'total_cycle_time': 0.0,
            'parameters': {
                'hours_back': hours_back,
                'max_profiles': max_profiles,
                'enable_embeddings': enable_embeddings,
                'quality_threshold': quality_threshold
            },
            'stages': {
                'initialization': {'status': 'pending', 'duration': 0.0, 'details': {}},
                'data_ingestion': {'status': 'pending', 'duration': 0.0, 'details': {}},
                'data_processing': {'status': 'pending', 'duration': 0.0, 'details': {}},
                'database_storage': {'status': 'pending', 'duration': 0.0, 'details': {}},
                'vector_embedding': {'status': 'pending', 'duration': 0.0, 'details': {}},
                'cleanup': {'status': 'pending', 'duration': 0.0, 'details': {}}
            },
            'results': {
                'files_discovered': 0,
                'files_downloaded': 0,
                'files_processed': 0,
                'profiles_parsed': 0,
                'profiles_validated': 0,
                'profiles_stored_postgres': 0,
                'profiles_stored_vector': 0,
                'embeddings_generated': 0
            },
            'performance': {
                'ingestion_rate': 0.0,
                'processing_rate': 0.0,
                'storage_rate': 0.0,
                'embedding_rate': 0.0
            },
            'errors': [],
            'warnings': [],
            'data_quality': {
                'average_quality_score': 0.0,
                'quality_distribution': {'high': 0, 'medium': 0, 'low': 0},
                'validation_failures': 0
            }
        }
        
        # Store active task
        self.pipeline_state.active_tasks[cycle_id] = {
            'start_time': datetime.utcnow(),
            'status': 'running',
            'progress': 0.0
        }
        
        logger.info(f"🚀 STARTING INTEGRATED ARGO PIPELINE CYCLE: {cycle_id}")
        logger.info("=" * 80)
        logger.info(f"⏰ Processing last {hours_back} hours of data")
        logger.info(f"📊 Maximum profiles: {max_profiles}")
        logger.info(f"🧠 Embeddings: {'Enabled' if enable_embeddings else 'Disabled'}")
        logger.info(f"🎯 Quality threshold: {quality_threshold}")
        
        try:
            # ==================== STAGE 1: INITIALIZATION ====================
            stage_start = time.time()
            cycle_result['stages']['initialization']['status'] = 'running'
            
            logger.info("🔧 STAGE 1: Pipeline initialization")
            
            # Initialize components if needed
            if not self.processor and PRODUCTION_PROCESSOR_AVAILABLE:
                self.processor = ARGOProductionProcessor()
            
            if not self.ingester and REAL_TIME_INGESTER_AVAILABLE:
                self.ingester = RealTimeARGOIngester()
            
            # Verify database connections
            await self._verify_database_connections()
            
            # Create processing directories
            await self._ensure_processing_directories()
            
            cycle_result['stages']['initialization'].update({
                'status': 'completed',
                'duration': time.time() - stage_start,
                'details': {
                    'processor_available': PRODUCTION_PROCESSOR_AVAILABLE,
                    'ingester_available': REAL_TIME_INGESTER_AVAILABLE,
                    'databases_verified': True
                }
            })
            
            self.pipeline_state.active_tasks[cycle_id]['progress'] = 0.1
            
            # ==================== STAGE 2: DATA INGESTION ====================
            stage_start = time.time()
            cycle_result['stages']['data_ingestion']['status'] = 'running'
            
            logger.info("📥 STAGE 2: Data ingestion and file discovery")
            
            # Discover available files
            available_files = await self._discover_available_files(hours_back, max_profiles)
            cycle_result['results']['files_discovered'] = len(available_files)
            
            if not available_files:
                logger.warning("⚠️ No NetCDF files found for processing")
                cycle_result['warnings'].append("No files available for processing")
                
                # Try to download new files if ingester is available
                if self.ingester:
                    logger.info("🔄 Attempting to download new files...")
                    try:
                        ingestion_result = await asyncio.wait_for(
                            self._run_data_ingestion(hours_back),
                            timeout=self.default_timeout / 3
                        )
                        
                        cycle_result['results']['files_downloaded'] = ingestion_result.get('files_downloaded', 0)
                        available_files = await self._discover_available_files(hours_back, max_profiles)
                        cycle_result['results']['files_discovered'] = len(available_files)
                        
                    except asyncio.TimeoutError:
                        cycle_result['errors'].append("Data ingestion timed out")
                    except Exception as e:
                        cycle_result['errors'].append(f"Data ingestion failed: {str(e)}")
            
            cycle_result['stages']['data_ingestion'].update({
                'status': 'completed' if available_files else 'failed',
                'duration': time.time() - stage_start,
                'details': {
                    'files_discovered': len(available_files),
                    'search_directories': self._get_search_directories(),
                    'time_range': f"Last {hours_back} hours"
                }
            })
            
            if not available_files:
                cycle_result['cycle_status'] = 'no_data'
                return await self._finalize_cycle_result(cycle_result, cycle_start_time)
            
            self.pipeline_state.active_tasks[cycle_id]['progress'] = 0.3
            
            # ==================== STAGE 3: DATA PROCESSING ====================
            stage_start = time.time()
            cycle_result['stages']['data_processing']['status'] = 'running'
            
            logger.info(f"📊 STAGE 3: Processing {len(available_files)} NetCDF files")
            
            if not self.processor:
                raise RuntimeError("Production processor not available")
            
            # Process NetCDF files
            processing_result = await asyncio.wait_for(
                self._process_netcdf_files(
                    available_files,
                    quality_threshold,
                    force_reprocess
                ),
                timeout=self.default_timeout
            )
            
            # Update results
            cycle_result['results'].update({
                'files_processed': processing_result.get('files_processed', 0),
                'profiles_parsed': processing_result.get('profiles_parsed', 0),
                'profiles_validated': processing_result.get('profiles_validated', 0)
            })
            
            # Update data quality metrics
            cycle_result['data_quality'].update(
                processing_result.get('quality_metrics', {})
            )
            
            cycle_result['stages']['data_processing'].update({
                'status': 'completed' if processing_result.get('success', False) else 'failed',
                'duration': time.time() - stage_start,
                'details': processing_result.get('processing_details', {})
            })
            
            if not processing_result.get('success', False):
                cycle_result['errors'].extend(processing_result.get('errors', []))
            
            processed_profiles = processing_result.get('processed_profiles', [])
            if not processed_profiles:
                cycle_result['cycle_status'] = 'no_valid_data'
                return await self._finalize_cycle_result(cycle_result, cycle_start_time)
            
            self.pipeline_state.active_tasks[cycle_id]['progress'] = 0.6
            
            # ==================== STAGE 4: DATABASE STORAGE ====================
            stage_start = time.time()
            cycle_result['stages']['database_storage']['status'] = 'running'
            
            logger.info(f"💾 STAGE 4: Storing {len(processed_profiles)} profiles in PostgreSQL")
            
            storage_result = await asyncio.wait_for(
                self._store_profiles_in_database(processed_profiles),
                timeout=self.default_timeout / 2
            )
            
            cycle_result['results']['profiles_stored_postgres'] = storage_result.get('stored_count', 0)
            
            cycle_result['stages']['database_storage'].update({
                'status': 'completed' if storage_result.get('success', False) else 'failed',
                'duration': time.time() - stage_start,
                'details': storage_result.get('storage_details', {})
            })
            
            if not storage_result.get('success', False):
                cycle_result['errors'].extend(storage_result.get('errors', []))
            
            self.pipeline_state.active_tasks[cycle_id]['progress'] = 0.8
            
            # ==================== STAGE 5: VECTOR EMBEDDING ====================
            if enable_embeddings:
                stage_start = time.time()
                cycle_result['stages']['vector_embedding']['status'] = 'running'
                
                logger.info(f"🧠 STAGE 5: Generating vector embeddings for {len(processed_profiles)} profiles")
                
                try:
                    embedding_result = await asyncio.wait_for(
                        self._generate_and_store_embeddings(processed_profiles),
                        timeout=self.default_timeout / 2
                    )
                    
                    cycle_result['results'].update({
                        'profiles_stored_vector': embedding_result.get('stored_count', 0),
                        'embeddings_generated': embedding_result.get('embeddings_generated', 0)
                    })
                    
                    cycle_result['stages']['vector_embedding'].update({
                        'status': 'completed' if embedding_result.get('success', False) else 'failed',
                        'duration': time.time() - stage_start,
                        'details': embedding_result.get('embedding_details', {})
                    })
                    
                    if not embedding_result.get('success', False):
                        cycle_result['warnings'].extend(embedding_result.get('errors', []))
                        
                except asyncio.TimeoutError:
                    cycle_result['warnings'].append("Vector embedding generation timed out")
                    cycle_result['stages']['vector_embedding']['status'] = 'timeout'
                    
            else:
                cycle_result['stages']['vector_embedding'].update({
                    'status': 'skipped',
                    'duration': 0.0,
                    'details': {'reason': 'Embeddings disabled by configuration'}
                })
            
            self.pipeline_state.active_tasks[cycle_id]['progress'] = 0.9
            
            # ==================== STAGE 6: CLEANUP ====================
            if cleanup_temp_files:
                stage_start = time.time()
                cycle_result['stages']['cleanup']['status'] = 'running'
                
                logger.info("🧹 STAGE 6: Cleanup and finalization")
                
                cleanup_result = await self._cleanup_temporary_files(available_files)
                
                cycle_result['stages']['cleanup'].update({
                    'status': 'completed',
                    'duration': time.time() - stage_start,
                    'details': cleanup_result
                })
            else:
                cycle_result['stages']['cleanup'].update({
                    'status': 'skipped',
                    'duration': 0.0,
                    'details': {'reason': 'Cleanup disabled by configuration'}
                })
            
            # ==================== FINAL STATUS DETERMINATION ====================
            
            # Calculate performance metrics
            total_time = time.time() - cycle_start_time
            if total_time > 0:
                cycle_result['performance'].update({
                    'ingestion_rate': cycle_result['results']['files_downloaded'] / total_time,
                    'processing_rate': cycle_result['results']['profiles_parsed'] / total_time,
                    'storage_rate': cycle_result['results']['profiles_stored_postgres'] / total_time,
                    'embedding_rate': cycle_result['results']['embeddings_generated'] / total_time
                })
            
            # Determine overall status
            if cycle_result['results']['profiles_stored_postgres'] > 0:
                if len(cycle_result['errors']) == 0:
                    cycle_result['cycle_status'] = 'success'
                else:
                    cycle_result['cycle_status'] = 'partial_success'
            else:
                cycle_result['cycle_status'] = 'failed'
            
            # Log detailed results
            await self._log_cycle_completion(cycle_result)
            
            return await self._finalize_cycle_result(cycle_result, cycle_start_time)
            
        except asyncio.TimeoutError:
            cycle_result['cycle_status'] = 'timeout'
            cycle_result['errors'].append("Pipeline cycle timed out")
            logger.error(f"⏰ Pipeline cycle {cycle_id} timed out")
            
        except Exception as e:
            cycle_result['cycle_status'] = 'failed'
            cycle_result['errors'].append(f"Pipeline exception: {str(e)}")
            logger.error(f"💥 Pipeline cycle {cycle_id} failed: {e}")
            self.pipeline_state.add_error(str(e), 'pipeline_execution')
            
        finally:
            # Cleanup active task
            self.pipeline_state.active_tasks.pop(cycle_id, None)
        
        return await self._finalize_cycle_result(cycle_result, cycle_start_time)
    
    async def _ensure_processing_directories(self):
        """Ensure all required processing directories exist"""
        directories = [
            Path(settings.DATA_DIR) / "netcdf",
            Path(settings.DATA_DIR) / "processed", 
            Path(settings.DATA_DIR) / "temp",
            Path(settings.DATA_DIR) / "failed",
            Path("logs")
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
    
    async def _discover_available_files(self, hours_back: int, max_files: int) -> List[str]:
        """Discover available NetCDF files for processing"""
        files = []
        cutoff_time = datetime.now() - timedelta(hours=hours_back)
        
        search_dirs = self._get_search_directories()
        
        for search_dir in search_dirs:
            if not search_dir.exists():
                continue
            
            # Search for NetCDF files
            for pattern in ['*.nc', '*.netcdf', '*.nc4']:
                for file_path in search_dir.rglob(pattern):
                    try:
                        file_time = datetime.fromtimestamp(file_path.stat().st_mtime)
                        if file_time >= cutoff_time:
                            files.append(str(file_path))
                    except Exception as e:
                        logger.debug(f"Error checking file {file_path}: {e}")
        
        # Sort by modification time (newest first) and limit
        files.sort(key=lambda f: Path(f).stat().st_mtime, reverse=True)
        files = files[:max_files]
        
        logger.info(f"🔍 Discovered {len(files)} NetCDF files in last {hours_back} hours")
        return files
    
    def _get_search_directories(self) -> List[Path]:
        """Get list of directories to search for NetCDF files"""
        return [
            Path(settings.DATA_DIR) / "netcdf",
            Path(settings.DATA_DIR) / "uploads",
            Path("data/netcdf"),
            Path("data/uploads")
        ]
    
    async def _run_data_ingestion(self, hours_back: int) -> Dict[str, Any]:
        """Run data ingestion if ingester is available"""
        if not self.ingester:
            return {'success': False, 'error': 'Ingester not available'}
        
        try:
            # Run ingestion for recent data
            result = await self.ingester.run_24_hour_ingestion(hours_back=hours_back)
            return {
                'success': result.get('status') == 'success',
                'files_downloaded': result.get('profiles_downloaded', 0),
                'details': result
            }
        except Exception as e:
            logger.error(f"❌ Data ingestion failed: {e}")
            return {'success': False, 'error': str(e)}
    
    async def _process_netcdf_files(
        self,
        file_paths: List[str],
        quality_threshold: float,
        force_reprocess: bool
    ) -> Dict[str, Any]:
        """Process NetCDF files using production processor"""
        
        if not self.processor:
            return {
                'success': False,
                'error': 'Production processor not available',
                'files_processed': 0,
                'profiles_parsed': 0,
                'processed_profiles': []
            }
        
        try:
            # Process files in batches to manage memory
            batch_size = 10
            all_processed_profiles = []
            total_files_processed = 0
            total_profiles_parsed = 0
            quality_scores = []
            validation_failures = 0
            
            for i in range(0, len(file_paths), batch_size):
                batch_files = file_paths[i:i + batch_size]
                
                logger.info(f"📊 Processing batch {i//batch_size + 1}: {len(batch_files)} files")
                
                # Process batch
                batch_results = []
                for file_path in batch_files:
                    try:
                        # Parse NetCDF file
                        profile_data = await self.processor.parse_real_netcdf_file(file_path)
                        
                        if profile_data:
                            # Validate quality
                            quality_score = profile_data.get('quality_score', 0.0)
                            quality_scores.append(quality_score)
                            
                            if quality_score >= quality_threshold:
                                batch_results.append(profile_data)
                                total_profiles_parsed += 1
                            else:
                                validation_failures += 1
                                logger.debug(f"Profile rejected: quality {quality_score} < {quality_threshold}")
                        
                        total_files_processed += 1
                        
                    except Exception as e:
                        logger.warning(f"⚠️ Failed to process file {file_path}: {e}")
                        validation_failures += 1
                
                all_processed_profiles.extend(batch_results)
                
                # Yield control to allow other operations
                await asyncio.sleep(0.1)
            
            # Calculate quality metrics
            quality_distribution = {'high': 0, 'medium': 0, 'low': 0}
            if quality_scores:
                for score in quality_scores:
                    if score >= 0.8:
                        quality_distribution['high'] += 1
                    elif score >= 0.5:
                        quality_distribution['medium'] += 1
                    else:
                        quality_distribution['low'] += 1
            
            return {
                'success': True,
                'files_processed': total_files_processed,
                'profiles_parsed': total_profiles_parsed,
                'profiles_validated': len(all_processed_profiles),
                'processed_profiles': all_processed_profiles,
                'quality_metrics': {
                    'average_quality_score': sum(quality_scores) / len(quality_scores) if quality_scores else 0.0,
                    'quality_distribution': quality_distribution,
                    'validation_failures': validation_failures
                },
                'processing_details': {
                    'batch_size': batch_size,
                    'total_batches': (len(file_paths) + batch_size - 1) // batch_size,
                    'quality_threshold': quality_threshold
                }
            }
            
        except Exception as e:
            logger.error(f"❌ NetCDF processing failed: {e}")
            return {
                'success': False,
                'error': str(e),
                'files_processed': 0,
                'profiles_parsed': 0,
                'processed_profiles': []
            }
    
    async def _store_profiles_in_database(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Store processed profiles in PostgreSQL database"""
        
        if not profiles:
            return {'success': True, 'stored_count': 0, 'storage_details': {}}
        
        try:
            # Use the production processor's storage method
            storage_result = await self.processor.store_profiles_in_postgresql(profiles)
            
            # Record processing log
            await self._record_processing_log(
                operation_type='profile_storage',
                records_processed=len(profiles),
                records_accepted=storage_result.get('stored_count', 0),
                processing_details={'storage_method': 'postgresql_bulk_insert'}
            )
            
            return {
                'success': storage_result.get('success', False),
                'stored_count': storage_result.get('stored_count', 0),
                'duplicate_count': storage_result.get('duplicate_count', 0),
                'error_count': storage_result.get('error_count', 0),
                'storage_details': {
                    'method': 'bulk_insert',
                    'success_rate': storage_result.get('success_rate', 0.0)
                },
                'errors': storage_result.get('errors', [])
            }
            
        except Exception as e:
            logger.error(f"❌ Database storage failed: {e}")
            return {
                'success': False,
                'stored_count': 0,
                'error': str(e),
                'errors': [str(e)]
            }
    
    async def _generate_and_store_embeddings(self, profiles: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate and store vector embeddings for profiles"""
        
        if not profiles:
            return {'success': True, 'stored_count': 0, 'embeddings_generated': 0}
        
        try:
            # Use vector database to add profiles with embeddings
            embedding_result = await add_profiles_to_vector_db(profiles)
            
            return {
                'success': embedding_result.get('success', False),
                'stored_count': embedding_result.get('profiles_added', 0),
                'embeddings_generated': embedding_result.get('embeddings_generated', 0),
                'embedding_details': {
                    'model': 'gemini-embedding-001',
                    'dimension': settings.EMBEDDING_DIMENSION,
                    'batch_size': settings.EMBEDDING_BATCH_SIZE,
                    'processing_time': embedding_result.get('processing_time_seconds', 0.0)
                },
                'errors': embedding_result.get('errors', [])
            }
            
        except Exception as e:
            logger.error(f"❌ Vector embedding generation failed: {e}")
            return {
                'success': False,
                'stored_count': 0,
                'embeddings_generated': 0,
                'error': str(e),
                'errors': [str(e)]
            }
    
    async def _cleanup_temporary_files(self, processed_files: List[str]) -> Dict[str, Any]:
        """Cleanup temporary files and organize processed data"""
        
        cleanup_results = {
            'files_moved': 0,
            'files_deleted': 0,
            'directories_cleaned': 0,
            'cleanup_errors': []
        }
        
        try:
            processed_dir = Path(settings.DATA_DIR) / "processed"
            processed_dir.mkdir(exist_ok=True)
            
            # Move processed files to processed directory
            cutoff_time = datetime.now() - timedelta(hours=1)
            
            for file_path in processed_files:
                try:
                    source_path = Path(file_path)
                    
                    # Only move files older than 1 hour to avoid conflicts
                    if source_path.exists():
                        file_time = datetime.fromtimestamp(source_path.stat().st_mtime)
                        
                        if file_time < cutoff_time:
                            # Create date-based subdirectory
                            date_dir = processed_dir / file_time.strftime('%Y%m%d')
                            date_dir.mkdir(exist_ok=True)
                            
                            dest_path = date_dir / source_path.name
                            
                            if not dest_path.exists():
                                source_path.rename(dest_path)
                                cleanup_results['files_moved'] += 1
                                logger.debug(f"Moved {source_path} to {dest_path}")
                        
                except Exception as e:
                    cleanup_results['cleanup_errors'].append(f"Error moving {file_path}: {str(e)}")
            
            # Clean up empty temporary directories
            temp_dirs = [
                Path(settings.DATA_DIR) / "temp",
                Path(settings.DATA_DIR) / "uploads"
            ]
            
            for temp_dir in temp_dirs:
                if temp_dir.exists():
                    try:
                        # Remove empty subdirectories
                        for subdir in temp_dir.iterdir():
                            if subdir.is_dir() and not any(subdir.iterdir()):
                                subdir.rmdir()
                                cleanup_results['directories_cleaned'] += 1
                    except Exception as e:
                        cleanup_results['cleanup_errors'].append(f"Error cleaning {temp_dir}: {str(e)}")
            
            logger.info(f"🧹 Cleanup completed: {cleanup_results['files_moved']} files moved, "
                       f"{cleanup_results['directories_cleaned']} directories cleaned")
            
        except Exception as e:
            logger.error(f"❌ Cleanup failed: {e}")
            cleanup_results['cleanup_errors'].append(str(e))
        
        return cleanup_results
    
    async def _record_processing_log(
        self,
        operation_type: str,
        records_processed: int = 0,
        records_accepted: int = 0,
        processing_details: Optional[Dict[str, Any]] = None
    ):
        """Record processing operation in database log"""
        
        try:
            async with db_manager.get_session() as session:
                log_entry = DataProcessingLog(
                    operation_type=operation_type,
                    operation_subtype='integrated_pipeline',
                    operation_status='success' if records_accepted > 0 else 'failed',
                    records_processed=records_processed,
                    records_accepted=records_accepted,
                    processing_parameters=json.dumps(processing_details or {}),
                    start_time=datetime.utcnow(),
                    end_time=datetime.utcnow()
                )
                
                session.add(log_entry)
                await session.commit()
                
        except Exception as e:
            logger.warning(f"⚠️ Failed to record processing log: {e}")
    
    async def _log_cycle_completion(self, cycle_result: Dict[str, Any]):
        """Log comprehensive cycle completion information"""
        
        logger.info("🎉 INTEGRATED PIPELINE CYCLE COMPLETE")
        logger.info("=" * 80)
        logger.info(f"🏆 Cycle ID: {cycle_result['cycle_id']}")
        logger.info(f"📊 Status: {cycle_result['cycle_status'].upper()}")
        logger.info(f"⏱️ Duration: {cycle_result['total_cycle_time']:.2f}s")
        
        # Results summary
        results = cycle_result['results']
        logger.info(f"📥 Files: {results['files_discovered']} discovered, {results['files_processed']} processed")
        logger.info(f"📊 Profiles: {results['profiles_parsed']} parsed, {results['profiles_validated']} validated")
        logger.info(f"💾 Storage: {results['profiles_stored_postgres']} PostgreSQL, {results['profiles_stored_vector']} Vector DB")
        logger.info(f"🧠 Embeddings: {results['embeddings_generated']} generated")
        
        # Performance metrics
        perf = cycle_result['performance']
        logger.info(f"🚀 Performance: {perf['processing_rate']:.2f} profiles/sec, {perf['storage_rate']:.2f} stored/sec")
        
        # Quality metrics
        quality = cycle_result['data_quality']
        logger.info(f"🎯 Quality: {quality['average_quality_score']:.3f} average score, "
                   f"{quality['validation_failures']} failures")
        
        # Stage completion
        completed_stages = [name for name, stage in cycle_result['stages'].items() 
                          if stage['status'] == 'completed']
        logger.info(f"✅ Stages completed: {', '.join(completed_stages)}")
        
        # Errors and warnings
        if cycle_result['errors']:
            logger.warning(f"⚠️ Errors: {len(cycle_result['errors'])}")
            for error in cycle_result['errors'][:3]:  # Show first 3 errors
                logger.warning(f"   - {error}")
        
        if cycle_result['warnings']:
            logger.info(f"⚠️ Warnings: {len(cycle_result['warnings'])}")
    
    async def _finalize_cycle_result(self, cycle_result: Dict[str, Any], cycle_start_time: float) -> Dict[str, Any]:
        """Finalize cycle result with timing and statistics updates"""
        
        # Complete timing information
        cycle_result['total_cycle_time'] = time.time() - cycle_start_time
        cycle_result['end_time'] = datetime.utcnow().isoformat()
        
        # Update pipeline statistics
        self.pipeline_state.update_stats(cycle_result)
        
        # Save cycle result to log file
        try:
            log_file = Path("logs/pipeline_cycles.jsonl")
            log_file.parent.mkdir(exist_ok=True)
            
            async with aiofiles.open(log_file, 'a') as f:
                await f.write(json.dumps(cycle_result, default=str) + '\n')
                
        except Exception as e:
            logger.warning(f"⚠️ Failed to save cycle log: {e}")
        
        return cycle_result
    
    # ==================== CONVENIENCE METHODS ====================
    
    async def run_daily_scheduled_cycle(self) -> Dict[str, Any]:
        """Run daily scheduled cycle optimized for production"""
        logger.info("📅 Starting daily scheduled ARGO pipeline cycle")
        
        return await self.run_complete_pipeline_cycle(
            hours_back=24,
            max_profiles=200,
            enable_embeddings=True,
            cleanup_temp_files=True,
            quality_threshold=0.5
        )
    
    async def run_test_cycle(self, max_profiles: int = 5) -> Dict[str, Any]:
        """Run test cycle for validation and debugging"""
        logger.info(f"🧪 Starting test cycle (max {max_profiles} profiles)")
        
        return await self.run_complete_pipeline_cycle(
            hours_back=48,
            max_profiles=max_profiles,
            enable_embeddings=True,
            cleanup_temp_files=False,
            quality_threshold=0.3  # Lower threshold for testing
        )
    
    async def run_competition_demo_cycle(self) -> Dict[str, Any]:
        """Run cycle optimized for competition demonstration"""
        logger.info("🏆 Starting competition demonstration cycle")
        
        return await self.run_complete_pipeline_cycle(
            hours_back=72,
            max_profiles=50,
            enable_embeddings=True,
            cleanup_temp_files=True,
            quality_threshold=0.6
        )
    
    def get_pipeline_statistics(self) -> Dict[str, Any]:
        """Get comprehensive pipeline statistics"""
        
        return {
            'pipeline_stats': self.pipeline_state.pipeline_stats,
            'health_status': self.pipeline_state.get_health_status(),
            'performance_history': self.pipeline_state.performance_history[-10:],  # Last 10 runs
            'error_history': self.pipeline_state.error_history[-5:],  # Last 5 errors
            'active_tasks': len(self.pipeline_state.active_tasks),
            'system_capabilities': {
                'processor_available': PRODUCTION_PROCESSOR_AVAILABLE,
                'ingester_available': REAL_TIME_INGESTER_AVAILABLE,
                'max_concurrent_operations': self.max_concurrent_operations,
                'default_timeout_minutes': self.default_timeout / 60
            },
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def get_active_tasks_status(self) -> Dict[str, Any]:
        """Get status of all active pipeline tasks"""
        
        active_status = {}
        current_time = datetime.utcnow()
        
        for task_id, task_info in self.pipeline_state.active_tasks.items():
            elapsed = (current_time - task_info['start_time']).total_seconds()
            
            active_status[task_id] = {
                'status': task_info['status'],
                'progress': task_info.get('progress', 0.0),
                'elapsed_seconds': elapsed,
                'start_time': task_info['start_time'].isoformat()
            }
        
        return {
            'active_task_count': len(active_status),
            'tasks': active_status,
            'timestamp': current_time.isoformat()
        }

# ==================== CONVENIENCE FUNCTIONS ====================

async def run_complete_argo_pipeline(
    hours_back: int = 24,
    max_profiles: int = 100,
    enable_embeddings: bool = True,
    **kwargs
) -> Dict[str, Any]:
    """
    🚀 CONVENIENCE FUNCTION: Run complete ARGO pipeline
    """
    async with IntegratedARGOPipeline() as pipeline:
        return await pipeline.run_complete_pipeline_cycle(
            hours_back=hours_back,
            max_profiles=max_profiles,
            enable_embeddings=enable_embeddings,
            **kwargs
        )

async def run_argo_pipeline_test(max_profiles: int = 5) -> Dict[str, Any]:
    """
    🧪 CONVENIENCE FUNCTION: Run ARGO pipeline test
    """
    async with IntegratedARGOPipeline() as pipeline:
        return await pipeline.run_test_cycle(max_profiles=max_profiles)

async def run_argo_pipeline_demo() -> Dict[str, Any]:
    """
    🏆 CONVENIENCE FUNCTION: Run ARGO pipeline for competition demo
    """
    async with IntegratedARGOPipeline() as pipeline:
        return await pipeline.run_competition_demo_cycle()

def get_argo_pipeline_status() -> Dict[str, Any]:
    """
    📊 CONVENIENCE FUNCTION: Get ARGO pipeline status
    """
    # Create temporary pipeline instance for status check
    pipeline = IntegratedARGOPipeline()
    return pipeline.get_pipeline_statistics()

# ==================== MODULE EXPORTS ====================

__all__ = [
    'IntegratedARGOPipeline',
    'run_complete_argo_pipeline',
    'run_argo_pipeline_test',
    'run_argo_pipeline_demo',
    'get_argo_pipeline_status'
]

# ==================== INITIALIZATION ====================

logger.info("🌊 Production-ready Integrated ARGO Pipeline loaded")
logger.info("🔗 Complete data flow: Ingestion → Processing → PostgreSQL → Vector DB")
logger.info(f"🔧 Components: Processor={PRODUCTION_PROCESSOR_AVAILABLE}, Ingester={REAL_TIME_INGESTER_AVAILABLE}")
logger.info("🏆 Competition-ready with comprehensive monitoring and error handling")
logger.info("✅ Module initialization complete")
