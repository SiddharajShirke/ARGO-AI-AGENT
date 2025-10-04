"""
test_pipeline.py - COMPREHENSIVE DATA PIPELINE TESTING
🧪 Tests complete flow: Data fetching → Processing → Storage → Vector DB
"""

import asyncio
import sys
import time
import json
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("PIPELINE-TEST")

class ARGOPipelineTest:
    """Complete ARGO pipeline testing suite"""
    
    def __init__(self):
        self.test_results = {
            'timestamp': datetime.utcnow().isoformat(),
            'tests_run': 0,
            'tests_passed': 0,
            'tests_failed': 0,
            'detailed_results': {}
        }
    
    async def test_database_connections(self) -> bool:
        """Test all database connections"""
        logger.info("🔧 Testing database connections...")
        
        try:
            # Test PostgreSQL
            from app.core.database import db_manager
            db_health = await db_manager.health_check()
            
            postgres_ok = db_health.get("database_connected", False)
            logger.info(f"PostgreSQL: {'✅ Connected' if postgres_ok else '❌ Failed'}")
            
            # Test Vector DB
            from app.core.vector_db import vector_db, check_vector_db_connection
            vector_ok = check_vector_db_connection()
            logger.info(f"ChromaDB: {'✅ Connected' if vector_ok else '❌ Failed'}")
            
            # Test Redis (if available)
            try:
                import redis
                r = redis.Redis(host='redis', port=6379, password='argo_redis_secure_2025', decode_responses=True)
                r.ping()
                redis_ok = True
                logger.info("Redis: ✅ Connected")
            except Exception as e:
                redis_ok = False
                logger.warning(f"Redis: ⚠️ Not available - {e}")
            
            self.test_results['detailed_results']['database_connections'] = {
                'postgres': postgres_ok,
                'chromadb': vector_ok,
                'redis': redis_ok,
                'overall': postgres_ok and vector_ok
            }
            
            return postgres_ok and vector_ok
            
        except Exception as e:
            logger.error(f"❌ Database connection test failed: {e}")
            return False
    
    async def test_argo_processor_initialization(self) -> bool:
        """Test ARGO processor initialization"""
        logger.info("🌊 Testing ARGO processor initialization...")
        
        try:
            from app.data.processor import ARGOProductionProcessor
            
            async with ARGOProductionProcessor() as processor:
                stats = processor.get_processing_statistics()
                
                logger.info(f"✅ Processor initialized - Capabilities: {stats['system_capabilities']}")
                
                self.test_results['detailed_results']['argo_processor'] = {
                    'initialized': True,
                    'capabilities': stats['system_capabilities']
                }
                
                return True
                
        except Exception as e:
            logger.error(f"❌ ARGO processor test failed: {e}")
            self.test_results['detailed_results']['argo_processor'] = {
                'initialized': False,
                'error': str(e)
            }
            return False
    
    async def test_integrated_pipeline_initialization(self) -> bool:
        """Test integrated pipeline initialization"""
        logger.info("🔗 Testing integrated pipeline initialization...")
        
        try:
            from app.data.integrated_argo_pipeline import IntegratedARGOPipeline
            
            async with IntegratedARGOPipeline() as pipeline:
                stats = pipeline.get_pipeline_statistics()
                
                logger.info(f"✅ Pipeline initialized - Health: {stats['health_status']}")
                
                self.test_results['detailed_results']['integrated_pipeline'] = {
                    'initialized': True,
                    'health_status': stats['health_status'],
                    'capabilities': stats['system_capabilities']
                }
                
                return True
                
        except Exception as e:
            logger.error(f"❌ Pipeline initialization test failed: {e}")
            self.test_results['detailed_results']['integrated_pipeline'] = {
                'initialized': False,
                'error': str(e)
            }
            return False
    
    async def test_sample_data_processing(self) -> bool:
        """Test processing with sample NetCDF data"""
        logger.info("📊 Testing sample data processing...")
        
        try:
            # Create sample data directory
            sample_dir = Path("data/samples")
            sample_dir.mkdir(parents=True, exist_ok=True)
            
            # Check if we have any sample NetCDF files
            sample_files = list(sample_dir.glob("*.nc"))
            
            if not sample_files:
                logger.warning("⚠️ No sample NetCDF files found - creating mock test")
                
                # Test with mock data instead
                mock_profile = {
                    'float_id': 'TEST_12345',
                    'cycle_number': 1,
                    'profile_date': datetime.utcnow(),
                    'latitude': 15.5,
                    'longitude': 65.5,
                    'ocean_region': 'Arabian Sea',
                    'temperature_profile': [28.5, 28.2, 27.8, 26.5, 25.2, 24.1, 23.0, 22.1, 21.5, 20.8],
                    'salinity_profile': [35.8, 35.9, 36.0, 36.1, 36.0, 35.9, 35.8, 35.7, 35.6, 35.5],
                    'pressure_profile': [5, 25, 50, 100, 150, 200, 300, 400, 500, 600],
                    'temperature_qc': ['1'] * 10,
                    'salinity_qc': ['1'] * 10,
                    'pressure_qc': ['1'] * 10,
                    'quality_score': 0.85,
                    'data_completeness': 0.95,
                    'qc_good_data_ratio': 1.0,
                    'max_depth': 600.0,
                    'file_path': 'mock_test_file.nc',
                    'processing_time_ms': 150.0,
                    'data_mode': 'R'
                }
                
                # Test storage functions
                from app.data.processor import ARGOProductionProcessor
                
                async with ARGOProductionProcessor() as processor:
                    # Test PostgreSQL storage
                    storage_result = await processor.store_profiles_in_postgresql([mock_profile])
                    
                    postgres_ok = storage_result['success'] and storage_result['stored_count'] > 0
                    logger.info(f"PostgreSQL storage: {'✅' if postgres_ok else '❌'} - {storage_result}")
                    
                    # Test vector embedding generation
                    embedding_result = await processor.generate_gemini_embeddings_for_profiles([mock_profile])
                    
                    vector_ok = embedding_result['success'] and embedding_result['embeddings_generated'] > 0
                    logger.info(f"Vector embeddings: {'✅' if vector_ok else '❌'} - {embedding_result}")
                
                self.test_results['detailed_results']['sample_processing'] = {
                    'processed': True,
                    'postgres_storage': postgres_ok,
                    'vector_embeddings': vector_ok,
                    'test_type': 'mock_data'
                }
                
                return postgres_ok and vector_ok
            
            else:
                # Process real sample files
                logger.info(f"📁 Found {len(sample_files)} sample files")
                
                from app.data.processor import ARGOProductionProcessor
                
                async with ARGOProductionProcessor() as processor:
                    pipeline_result = await processor.run_complete_production_pipeline(
                        netcdf_files=[str(f) for f in sample_files[:3]],  # Process first 3 files
                        enable_embeddings=True
                    )
                
                success = pipeline_result['pipeline_status'] in ['success', 'partial_success']
                
                logger.info(f"Sample processing: {'✅' if success else '❌'} - {pipeline_result['pipeline_status']}")
                
                self.test_results['detailed_results']['sample_processing'] = {
                    'processed': success,
                    'pipeline_result': pipeline_result,
                    'test_type': 'real_data'
                }
                
                return success
                
        except Exception as e:
            logger.error(f"❌ Sample processing test failed: {e}")
            self.test_results['detailed_results']['sample_processing'] = {
                'processed': False,
                'error': str(e)
            }
            return False
    
    async def test_api_endpoints(self) -> bool:
        """Test API endpoints"""
        logger.info("🔌 Testing API endpoints...")
        
        try:
            import aiohttp
            
            base_url = "http://localhost:8002"
            
            async with aiohttp.ClientSession() as session:
                # Test basic health
                async with session.get(f"{base_url}/health") as resp:
                    health_data = await resp.json()
                    health_ok = resp.status == 200
                
                # Test system status
                async with session.get(f"{base_url}/api/v2/system-status") as resp:
                    system_status = await resp.json()
                    system_ok = resp.status == 200
                
                # Test ARGO status
                try:
                    async with session.get(f"{base_url}/api/v2/admin/argo-status") as resp:
                        argo_status = await resp.json()
                        argo_ok = resp.status == 200
                except:
                    argo_ok = False
                
                logger.info(f"API Health: {'✅' if health_ok else '❌'}")
                logger.info(f"System Status: {'✅' if system_ok else '❌'}")
                logger.info(f"ARGO Status: {'✅' if argo_ok else '❌'}")
                
                self.test_results['detailed_results']['api_endpoints'] = {
                    'health': health_ok,
                    'system_status': system_ok,
                    'argo_status': argo_ok,
                    'overall': health_ok and system_ok
                }
                
                return health_ok and system_ok
                
        except Exception as e:
            logger.error(f"❌ API endpoint test failed: {e}")
            self.test_results['detailed_results']['api_endpoints'] = {
                'overall': False,
                'error': str(e)
            }
            return False
    
    async def test_full_pipeline_cycle(self) -> bool:
        """Test complete pipeline cycle"""
        logger.info("🚀 Testing complete pipeline cycle...")
        
        try:
            from app.data.integrated_argo_pipeline import IntegratedARGOPipeline
            
            async with IntegratedARGOPipeline() as pipeline:
                # Run a small test cycle
                result = await pipeline.run_test_cycle(max_profiles=3)
                
                success = result['cycle_status'] in ['success', 'partial_success', 'no_data']
                
                logger.info(f"Pipeline cycle: {'✅' if success else '❌'} - Status: {result['cycle_status']}")
                logger.info(f"Processed: {result.get('profiles_processed', 0)} profiles")
                logger.info(f"PostgreSQL: {result.get('profiles_stored_postgres', 0)} stored")
                logger.info(f"Vector DB: {result.get('profiles_stored_vector', 0)} embeddings")
                
                self.test_results['detailed_results']['full_pipeline'] = {
                    'completed': success,
                    'cycle_result': result
                }
                
                return success
                
        except Exception as e:
            logger.error(f"❌ Full pipeline test failed: {e}")
            self.test_results['detailed_results']['full_pipeline'] = {
                'completed': False,
                'error': str(e)
            }
            return False
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run comprehensive test suite"""
        logger.info("🧪 STARTING COMPREHENSIVE ARGO PIPELINE TESTS")
        logger.info("=" * 60)
        
        test_cases = [
            ("Database Connections", self.test_database_connections),
            ("ARGO Processor Init", self.test_argo_processor_initialization),
            ("Pipeline Init", self.test_integrated_pipeline_initialization),
            ("Sample Processing", self.test_sample_data_processing),
            ("API Endpoints", self.test_api_endpoints),
            ("Full Pipeline Cycle", self.test_full_pipeline_cycle)
        ]
        
        for test_name, test_func in test_cases:
            self.test_results['tests_run'] += 1
            
            logger.info(f"\n🔍 Running: {test_name}")
            start_time = time.time()
            
            try:
                success = await test_func()
                test_time = time.time() - start_time
                
                if success:
                    self.test_results['tests_passed'] += 1
                    logger.info(f"✅ {test_name} PASSED ({test_time:.2f}s)")
                else:
                    self.test_results['tests_failed'] += 1
                    logger.error(f"❌ {test_name} FAILED ({test_time:.2f}s)")
                    
            except Exception as e:
                self.test_results['tests_failed'] += 1
                test_time = time.time() - start_time
                logger.error(f"💥 {test_name} CRASHED ({test_time:.2f}s): {e}")
        
        # Calculate success rate
        success_rate = (self.test_results['tests_passed'] / 
                       self.test_results['tests_run'] * 100)
        
        logger.info("\n🎉 TEST SUITE COMPLETE")
        logger.info("=" * 60)
        logger.info(f"📊 Tests Run: {self.test_results['tests_run']}")
        logger.info(f"✅ Passed: {self.test_results['tests_passed']}")
        logger.info(f"❌ Failed: {self.test_results['tests_failed']}")
        logger.info(f"📈 Success Rate: {success_rate:.1f}%")
        
        if success_rate >= 80:
            logger.info("🏆 SYSTEM IS READY FOR PRODUCTION!")
        elif success_rate >= 60:
            logger.warning("⚠️ System partially ready - check failed tests")
        else:
            logger.error("🚨 System needs attention - multiple failures detected")
        
        # Save results
        results_file = Path("logs/pipeline_test_results.json")
        results_file.parent.mkdir(exist_ok=True)
        
        with open(results_file, 'w') as f:
            json.dump(self.test_results, f, indent=2, default=str)
        
        logger.info(f"📁 Test results saved to: {results_file}")
        
        return self.test_results

# Run the tests
async def main():
    """Main test execution"""
    
    # Add app directory to Python path
    sys.path.append(str(Path(__file__).parent))
    
    tester = ARGOPipelineTest()
    results = await tester.run_all_tests()
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
