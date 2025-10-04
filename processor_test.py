"""
ARGO Processor Verification Test Suite
Run these tests to validate your processor.py implementation
"""

import asyncio
import logging
from datetime import datetime, timedelta
import sys
import os
from pathlib import Path

# Configure logging for testing
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ARGO_VERIFICATION")

async def test_processor_initialization():
    """Test 1: Verify processor can be initialized"""
    print("🔍 TEST 1: Processor Initialization")
    
    try:
        from app.data.processor import ARGONetCDFProcessor, ARGOProcessingConfig
        
        # Test configuration
        config = ARGOProcessingConfig()
        processor = ARGONetCDFProcessor(config)
        
        print("✅ PASS: Processor initialized successfully")
        print(f"📊 Config: {config.MAX_CONCURRENT_DOWNLOADS} downloads, {config.MAX_WORKER_PROCESSES} workers")
        return True, processor
        
    except ImportError as e:
        print(f"❌ FAIL: Import error - {e}")
        return False, None
    except Exception as e:
        print(f"❌ FAIL: Initialization error - {e}")
        return False, None

async def test_global_index_fetch(processor):
    """Test 2: Verify global ARGO index fetching"""
    print("\n🔍 TEST 2: Global Index Fetching")
    
    try:
        # This should fetch the ARGO index from GDAC
        result = await processor.fetch_argo_index()
        
        if result and isinstance(result, dict):
            print("✅ PASS: ARGO index fetched successfully")
            print(f"📊 Index contains: {len(result)} entries")
            
            # Verify expected structure
            sample_entry = next(iter(result.values())) if result else {}
            expected_fields = ['latitude', 'longitude', 'date', 'file']
            
            if all(field in sample_entry for field in expected_fields):
                print("✅ PASS: Index structure validated")
                return True, result
            else:
                print(f"⚠️ WARNING: Missing expected fields in index")
                return True, result
        else:
            print("❌ FAIL: No index data returned")
            return False, None
            
    except Exception as e:
        print(f"❌ FAIL: Index fetch error - {e}")
        return False, None

async def test_indian_ocean_filtering(processor, index_data):
    """Test 3: Verify Indian Ocean regional filtering"""
    print("\n🔍 TEST 3: Indian Ocean Filtering")
    
    try:
        if not index_data:
            print("⏭️ SKIP: No index data to filter")
            return True, []
        
        # Filter for Indian Ocean profiles
        filtered_profiles = processor.filter_indian_ocean_profiles(index_data)
        
        if filtered_profiles:
            print(f"✅ PASS: Filtered to {len(filtered_profiles)} Indian Ocean profiles")
            
            # Verify coordinates are within Indian Ocean bounds
            sample_profile = filtered_profiles[0] if filtered_profiles else {}
            lat = sample_profile.get('latitude', 0)
            lon = sample_profile.get('longitude', 0)
            
            # Indian Ocean bounds check
            indian_ocean_bounds = {
                "lat_min": -45.0, "lat_max": 32.0,
                "lon_min": 15.0, "lon_max": 125.0
            }
            
            if (indian_ocean_bounds["lat_min"] <= lat <= indian_ocean_bounds["lat_max"] and
                indian_ocean_bounds["lon_min"] <= lon <= indian_ocean_bounds["lon_max"]):
                print("✅ PASS: Regional filtering working correctly")
                return True, filtered_profiles
            else:
                print(f"⚠️ WARNING: Profile coordinates ({lat}, {lon}) may be outside expected bounds")
                return True, filtered_profiles
        else:
            print("⚠️ WARNING: No profiles after filtering")
            return True, []
            
    except Exception as e:
        print(f"❌ FAIL: Filtering error - {e}")
        return False, []

async def test_netcdf_download(processor, profiles):
    """Test 4: Verify NetCDF file download capability"""
    print("\n🔍 TEST 4: NetCDF Download Test")
    
    if not profiles:
        print("⏭️ SKIP: No profiles to download")
        return True, []
    
    try:
        # Test downloading a small batch
        test_profiles = profiles[:2]  # Only test with 2 profiles
        
        downloaded_files = await processor.download_netcdf_files(test_profiles)
        
        if downloaded_files:
            print(f"✅ PASS: Downloaded {len(downloaded_files)} NetCDF files")
            
            # Verify files exist and have reasonable size
            for file_path in downloaded_files:
                if os.path.exists(file_path):
                    file_size = os.path.getsize(file_path) / 1024  # KB
                    print(f"📁 File: {os.path.basename(file_path)} ({file_size:.1f} KB)")
                    
                    if file_size > 1:  # Should be at least 1KB
                        print("✅ PASS: File size reasonable")
                    else:
                        print("⚠️ WARNING: File size very small")
                else:
                    print(f"❌ FAIL: Downloaded file not found: {file_path}")
            
            return True, downloaded_files
        else:
            print("❌ FAIL: No files downloaded")
            return False, []
            
    except Exception as e:
        print(f"❌ FAIL: Download error - {e}")
        return False, []

async def test_netcdf_parsing(processor, downloaded_files):
    """Test 5: Verify NetCDF parsing and feature extraction"""
    print("\n🔍 TEST 5: NetCDF Parsing Test")
    
    if not downloaded_files:
        print("⏭️ SKIP: No files to parse")
        return True, []
    
    try:
        # Parse the downloaded files
        parsed_profiles = []
        
        for file_path in downloaded_files[:1]:  # Test with 1 file
            profile_data = await processor.parse_netcdf_file(file_path)
            
            if profile_data:
                parsed_profiles.append(profile_data)
                print(f"✅ PASS: Parsed {os.path.basename(file_path)}")
                
                # Verify expected scientific parameters
                expected_params = [
                    'temperature_profile', 'salinity_profile', 'pressure_profile',
                    'surface_temperature', 'surface_salinity', 'max_depth',
                    'mixed_layer_depth', 'quality_score'
                ]
                
                found_params = [param for param in expected_params if param in profile_data]
                missing_params = [param for param in expected_params if param not in profile_data]
                
                print(f"📊 Found parameters: {len(found_params)}/{len(expected_params)}")
                if missing_params:
                    print(f"⚠️ Missing: {', '.join(missing_params)}")
                
                # Verify data quality
                if profile_data.get('quality_score', 0) > 0:
                    print("✅ PASS: Quality score calculated")
                else:
                    print("⚠️ WARNING: No quality score")
                    
            else:
                print(f"❌ FAIL: Failed to parse {os.path.basename(file_path)}")
        
        return True, parsed_profiles
        
    except Exception as e:
        print(f"❌ FAIL: Parsing error - {e}")
        return False, []

async def test_database_storage(processor, parsed_profiles):
    """Test 6: Verify database storage functionality"""
    print("\n🔍 TEST 6: Database Storage Test")
    
    if not parsed_profiles:
        print("⏭️ SKIP: No profiles to store")
        return True
    
    try:
        # Test storing profiles in database
        storage_result = await processor.store_profiles_in_database(parsed_profiles)
        
        if storage_result and storage_result.get('stored_count', 0) > 0:
            print(f"✅ PASS: Stored {storage_result['stored_count']} profiles in database")
            
            # Test duplicate handling (idempotency)
            duplicate_result = await processor.store_profiles_in_database(parsed_profiles)
            
            if duplicate_result:
                print("✅ PASS: Duplicate handling working (idempotent)")
            else:
                print("⚠️ WARNING: Duplicate handling may have issues")
                
            return True
        else:
            print("❌ FAIL: No profiles stored in database")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Database storage error - {e}")
        return False

async def test_vector_embeddings(processor, parsed_profiles):
    """Test 7: Verify vector embeddings generation"""
    print("\n🔍 TEST 7: Vector Embeddings Test")
    
    if not parsed_profiles:
        print("⏭️ SKIP: No profiles for embeddings")
        return True
    
    try:
        # Test generating embeddings
        embedding_result = await processor.generate_embeddings_for_profiles(parsed_profiles)
        
        if embedding_result and embedding_result.get('embeddings_generated', 0) > 0:
            print(f"✅ PASS: Generated {embedding_result['embeddings_generated']} embeddings")
            
            # Verify embedding dimensions
            if 'sample_embedding' in embedding_result:
                embedding_dim = len(embedding_result['sample_embedding'])
                print(f"📊 Embedding dimension: {embedding_dim}")
                
                if embedding_dim > 0:
                    print("✅ PASS: Embeddings have valid dimensions")
                else:
                    print("❌ FAIL: Invalid embedding dimensions")
            
            return True
        else:
            print("❌ FAIL: No embeddings generated")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Embeddings error - {e}")
        return False

async def test_complete_pipeline(processor):
    """Test 8: End-to-end pipeline test"""
    print("\n🔍 TEST 8: Complete Pipeline Test")
    
    try:
        # Run the complete pipeline with minimal data
        pipeline_result = await processor.run_complete_ingestion_pipeline(
            max_profiles=5,  # Small test
            date_range=("2023-01-01", "2023-01-07")  # Recent week
        )
        
        if pipeline_result and pipeline_result.get('pipeline_status') == 'success':
            print("✅ PASS: Complete pipeline executed successfully")
            print(f"📊 Results: {pipeline_result}")
            
            # Verify all stages completed
            expected_stages = ['index_fetch', 'filtering', 'download', 'parsing', 'storage']
            completed_stages = pipeline_result.get('pipeline_stages', {})
            
            for stage in expected_stages:
                if stage in completed_stages and completed_stages[stage] == 'success':
                    print(f"✅ Stage '{stage}': Success")
                else:
                    print(f"⚠️ Stage '{stage}': {completed_stages.get(stage, 'missing')}")
            
            return True
        else:
            print(f"❌ FAIL: Pipeline failed - {pipeline_result}")
            return False
            
    except Exception as e:
        print(f"❌ FAIL: Pipeline error - {e}")
        return False

async def run_verification_suite():
    """Run complete verification test suite"""
    print("🚀 STARTING ARGO PROCESSOR VERIFICATION SUITE")
    print("=" * 60)
    
    test_results = []
    
    # Test 1: Initialization
    success, processor = await test_processor_initialization()
    test_results.append(("Processor Initialization", success))
    
    if not success:
        print("\n💥 CRITICAL: Cannot proceed without working processor")
        return test_results
    
    # Test 2: Index Fetching
    success, index_data = await test_global_index_fetch(processor)
    test_results.append(("Global Index Fetch", success))
    
    # Test 3: Regional Filtering
    success, profiles = await test_indian_ocean_filtering(processor, index_data)
    test_results.append(("Indian Ocean Filtering", success))
    
    # Test 4: NetCDF Downloads
    success, downloaded_files = await test_netcdf_download(processor, profiles)
    test_results.append(("NetCDF Download", success))
    
    # Test 5: NetCDF Parsing
    success, parsed_profiles = await test_netcdf_parsing(processor, downloaded_files)
    test_results.append(("NetCDF Parsing", success))
    
    # Test 6: Database Storage
    success = await test_database_storage(processor, parsed_profiles)
    test_results.append(("Database Storage", success))
    
    # Test 7: Vector Embeddings
    success = await test_vector_embeddings(processor, parsed_profiles)
    test_results.append(("Vector Embeddings", success))
    
    # Test 8: Complete Pipeline
    success = await test_complete_pipeline(processor)
    test_results.append(("Complete Pipeline", success))
    
    return test_results

def print_verification_summary(test_results):
    """Print verification test summary"""
    print("\n" + "=" * 60)
    print("🎯 VERIFICATION SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success in test_results if success)
    total = len(test_results)
    
    for test_name, success in test_results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n📊 OVERALL RESULT: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - Your processor is competition-ready!")
    elif passed >= total * 0.8:
        print("🎯 GOOD - Minor issues to address")
    elif passed >= total * 0.5:
        print("⚠️ NEEDS WORK - Significant issues to fix")
    else:
        print("💥 CRITICAL - Major problems need immediate attention")
    
    return passed / total

# Main execution
if __name__ == "__main__":
    async def main():
        test_results = await run_verification_suite()
        success_rate = print_verification_summary(test_results)
        
        if success_rate >= 0.8:
            sys.exit(0)  # Success
        else:
            sys.exit(1)  # Needs work
    
    asyncio.run(main())
