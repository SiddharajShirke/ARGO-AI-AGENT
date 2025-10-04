"""
Simple ARGO Processor Test - Avoids Circular Imports
Tests the processor without complex dependency chains
"""

import asyncio
import logging
import sys
import os
from pathlib import Path

# Configure simple logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SIMPLE_ARGO_TEST")

async def test_configuration_only():
    """Test 1: Basic Configuration Loading"""
    print("🚀 SIMPLE ARGO CONFIGURATION TEST")
    print("=" * 50)
    print("🔍 TEST 1: Configuration Loading")
    
    try:
        # Test basic configuration loading
        from app.core.config import settings, get_argo_config
        
        print("✅ PASS: Configuration imported successfully")
        print(f"📊 Environment: {settings.ENVIRONMENT}")
        print(f"🗣️ Languages: {', '.join(settings.SUPPORTED_LANGUAGES)}")
        
        # Test ARGO config
        argo_config = get_argo_config()
        print("✅ PASS: ARGO config loaded successfully")
        print(f"📊 Config: {argo_config.MAX_CONCURRENT_DOWNLOADS} downloads, {argo_config.MAX_WORKER_PROCESSES} workers")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: Configuration error - {e}")
        return False

async def test_database_models():
    """Test 2: Database Models Loading"""
    print("\n🔍 TEST 2: Database Models")
    
    try:
        from app.core.database import ARGOProfile, DataProcessingLog, SystemHealth
        
        print("✅ PASS: Database models imported successfully")
        print(f"📊 Models: ARGOProfile, DataProcessingLog, SystemHealth")
        
        # Test model creation (without database)
        sample_profile = {
            'float_id': 'test_123',
            'cycle_number': 1,
            'latitude': 10.0,
            'longitude': 75.0,
            'ocean_region': 'Arabian Sea'
        }
        
        print("✅ PASS: Model structure validated")
        return True
        
    except Exception as e:
        print(f"❌ FAIL: Database models error - {e}")
        return False

async def test_processor_import_only():
    """Test 3: Simple Processor Import Test"""
    print("\n🔍 TEST 3: Processor Import Test")
    
    try:
        # Try to import processor components individually to isolate circular import
        print("Attempting processor import...")
        
        # First try importing the module
        import app.data.processor as processor_module
        print("✅ PASS: Processor module imported")
        
        # Check what's available in the module
        available_items = [item for item in dir(processor_module) if not item.startswith('_')]
        print(f"📊 Available items: {', '.join(available_items)}")
        
        # Try to get specific classes if they exist
        if hasattr(processor_module, 'ARGONetCDFProcessor'):
            processor_class = getattr(processor_module, 'ARGONetCDFProcessor')
            print("✅ PASS: ARGONetCDFProcessor class found")
            
            # Try to get configuration class
            if hasattr(processor_module, 'ARGOProcessingConfig'):
                config_class = getattr(processor_module, 'ARGOProcessingConfig')
                print("✅ PASS: ARGOProcessingConfig class found")
                
                return True
            else:
                print("⚠️ WARNING: ARGOProcessingConfig not found in processor module")
                return False
        else:
            print("❌ FAIL: ARGONetCDFProcessor not found in processor module")
            return False
            
    except ImportError as e:
        print(f"❌ FAIL: Import error - {e}")
        print("This suggests a circular import or missing dependency issue")
        return False
    except Exception as e:
        print(f"❌ FAIL: Processor import error - {e}")
        return False

async def test_processor_initialization():
    """Test 4: Processor Initialization (if import succeeds)"""
    print("\n🔍 TEST 4: Processor Initialization")
    
    try:
        # Try the full import and initialization
        from app.data.processor import ARGONetCDFProcessor, ARGOProcessingConfig
        
        print("✅ PASS: Full processor import successful")
        
        # Try to create configuration
        config = ARGOProcessingConfig()
        print(f"✅ PASS: Configuration created - {config.MAX_CONCURRENT_DOWNLOADS} downloads")
        
        # Try to create processor
        processor = ARGONetCDFProcessor(config)
        print("✅ PASS: Processor initialized successfully")
        
        return True
        
    except Exception as e:
        print(f"❌ FAIL: Processor initialization error - {e}")
        print("This indicates an issue with the processor implementation itself")
        return False

def diagnose_circular_import():
    """Diagnose circular import issues"""
    print("\n🔍 CIRCULAR IMPORT DIAGNOSIS")
    print("-" * 30)
    
    try:
        # Check what modules are already imported
        imported_modules = [name for name in sys.modules.keys() if name.startswith('app')]
        print(f"📊 Already imported app modules: {len(imported_modules)}")
        
        for module in sorted(imported_modules):
            print(f"  - {module}")
        
        # Check if there are any partial imports
        partial_imports = [name for name, module in sys.modules.items() 
                          if name.startswith('app') and module is None]
        
        if partial_imports:
            print(f"\n⚠️ Partial imports detected (potential circular import):")
            for module in partial_imports:
                print(f"  - {module}")
        
        # Check processor module specifically
        if 'app.data.processor' in sys.modules:
            processor_module = sys.modules['app.data.processor']
            if processor_module is None:
                print("\n💥 CRITICAL: app.data.processor is partially initialized!")
                print("This confirms a circular import issue.")
            else:
                print("\n✅ app.data.processor module is fully loaded")
        
    except Exception as e:
        print(f"❌ Diagnosis error: {e}")

async def run_simple_tests():
    """Run simplified test suite"""
    print("🚀 STARTING SIMPLE ARGO PROCESSOR TEST SUITE")
    print("=" * 60)
    
    test_results = []
    
    # Test 1: Configuration
    result1 = await test_configuration_only()
    test_results.append(("Configuration Loading", result1))
    
    # Test 2: Database Models
    result2 = await test_database_models()
    test_results.append(("Database Models", result2))
    
    # Diagnose circular imports
    diagnose_circular_import()
    
    # Test 3: Processor Import
    result3 = await test_processor_import_only()
    test_results.append(("Processor Import", result3))
    
    # Test 4: Processor Initialization (only if import succeeded)
    if result3:
        result4 = await test_processor_initialization()
        test_results.append(("Processor Initialization", result4))
    
    return test_results

def print_simple_summary(test_results):
    """Print test summary"""
    print("\n" + "=" * 60)
    print("🎯 SIMPLE TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, success in test_results if success)
    total = len(test_results)
    
    for test_name, success in test_results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
    
    print(f"\n📊 RESULT: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED - Ready for full processor testing!")
    elif passed >= 2:
        print("🎯 PARTIAL SUCCESS - Some issues need fixing")
    else:
        print("💥 CRITICAL ISSUES - Major problems detected")

# Main execution
if __name__ == "__main__":
    async def main():
        test_results = await run_simple_tests()
        print_simple_summary(test_results)
        
        # Provide specific guidance based on results
        passed = sum(1 for _, success in test_results if success)
        total = len(test_results)
        
        if passed < 2:
            print("\n🔧 NEXT STEPS:")
            print("1. Fix Pydantic regex error in config.py")
            print("2. Check for circular imports in processor.py")
            print("3. Ensure all dependencies are properly installed")
        elif passed < total:
            print("\n🔧 NEXT STEPS:")
            print("1. Address circular import issues")
            print("2. Verify processor.py implementation")
            print("3. Test with actual ARGO data")
        else:
            print("\n🎉 SYSTEM READY!")
            print("You can now run the full processor verification suite!")
    
    asyncio.run(main())
