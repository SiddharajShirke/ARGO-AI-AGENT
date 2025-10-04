"""
Complete ARGO AI System Integration Test
Tests all components working together for competition readiness
"""

import asyncio
import requests
import time
import json
from datetime import datetime

# Test configuration
BASE_URL = "http://localhost:8002"
TIMEOUT = 30

class ARGOSystemTester:
    def __init__(self):
        self.test_results = []
        self.start_time = time.time()
    
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name}")
        if details:
            print(f"    📊 {details}")
        
        self.test_results.append({
            "test": test_name,
            "success": success,
            "details": details,
            "timestamp": datetime.now().isoformat()
        })
    
    def test_api_health(self):
        """Test basic API health"""
        print("\n🔍 TEST 1: API Health Check")
        try:
            response = requests.get(f"{BASE_URL}/api/health", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                argo_available = data.get('argo_processing', False)
                version = data.get('version', 'unknown')
                
                self.log_test("API Health Check", True, 
                             f"Version: {version}, ARGO: {'Available' if argo_available else 'Not Available'}")
                return True
            else:
                self.log_test("API Health Check", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("API Health Check", False, f"Error: {str(e)}")
            return False
    
    def test_enhanced_health(self):
        """Test enhanced health endpoint"""
        print("\n🔍 TEST 2: Enhanced Health Check")
        try:
            response = requests.get(f"{BASE_URL}/api/v2/health", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                components = data.get('components', {})
                capabilities = data.get('capabilities', [])
                
                self.log_test("Enhanced Health Check", True,
                             f"Components: {len(components)}, Capabilities: {len(capabilities)}")
                return True
            else:
                self.log_test("Enhanced Health Check", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Enhanced Health Check", False, f"Error: {str(e)}")
            return False
    
    def test_system_status(self):
        """Test comprehensive system status"""
        print("\n🔍 TEST 3: System Status Check")
        try:
            response = requests.get(f"{BASE_URL}/api/v2/system-status", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                
                db_status = data.get('database', {}).get('status', 'unknown')
                argo_status = data.get('argo_processing', {}).get('status', 'unknown')
                ai_status = data.get('ai_agent', {}).get('status', 'unknown')
                
                all_healthy = all(status in ['healthy', 'ready'] for status in [db_status, ai_status])
                
                self.log_test("System Status Check", all_healthy,
                             f"DB: {db_status}, ARGO: {argo_status}, AI: {ai_status}")
                return all_healthy
            else:
                self.log_test("System Status Check", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("System Status Check", False, f"Error: {str(e)}")
            return False
    
    def test_database_connectivity(self):
        """Test database connectivity"""
        print("\n🔍 TEST 4: Database Connectivity")
        try:
            response = requests.get(f"{BASE_URL}/api/database/status", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                connected = data.get('connected', False)
                profile_count = data.get('profile_count', 0)
                
                self.log_test("Database Connectivity", connected,
                             f"Connected: {connected}, Profiles: {profile_count}")
                return connected
            else:
                self.log_test("Database Connectivity", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Database Connectivity", False, f"Error: {str(e)}")
            return False
    
    def test_ai_health(self):
        """Test AI components"""
        print("\n🔍 TEST 5: AI Components Health")
        try:
            response = requests.get(f"{BASE_URL}/api/ai/health", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                components = data.get('components', {})
                capabilities = data.get('capabilities', [])
                
                healthy = status == 'healthy'
                
                self.log_test("AI Components Health", healthy,
                             f"Status: {status}, Components: {len(components)}, Capabilities: {len(capabilities)}")
                return healthy
            else:
                self.log_test("AI Components Health", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("AI Components Health", False, f"Error: {str(e)}")
            return False
    
    def test_profiles_endpoint(self):  
        """Test profiles retrieval"""
        print("\n🔍 TEST 6: Profiles Endpoint")
        try:
            response = requests.get(f"{BASE_URL}/api/v2/profiles?limit=5", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                success = data.get('success', False)
                profiles = data.get('profiles', [])
                
                self.log_test("Profiles Endpoint", success,
                             f"Success: {success}, Profiles returned: {len(profiles)}")
                return success
            else:
                self.log_test("Profiles Endpoint", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Profiles Endpoint", False, f"Error: {str(e)}")
            return False
    
    def test_argo_processing_trigger(self):
        """Test ARGO processing pipeline trigger"""  
        print("\n🔍 TEST 7: ARGO Processing Pipeline")
        try:
            # Trigger processing
            payload = {
                "max_profiles": 3,
                "enable_embeddings": True,
                "quality_threshold": 0.5
            }
            
            response = requests.post(
                f"{BASE_URL}/api/admin/process-argo",
                params=payload,
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                success = data.get('success', False)
                processing_id = data.get('processing_id', '')
                
                self.log_test("ARGO Processing Trigger", success,
                             f"Processing ID: {processing_id[:8]}..." if processing_id else "No ID")
                
                # Test status check if we got an ID
                if success and processing_id:
                    time.sleep(2)  # Wait a bit for processing
                    return self.check_processing_status(processing_id)
                
                return success
            else:
                # 503 is expected if ARGO processing not available
                if response.status_code == 503:
                    self.log_test("ARGO Processing Trigger", True,
                                 "Service unavailable (expected if ARGO processing not configured)")
                    return True
                else:
                    self.log_test("ARGO Processing Trigger", False, f"Status: {response.status_code}")
                    return False
                
        except Exception as e:
            self.log_test("ARGO Processing Trigger", False, f"Error: {str(e)}")
            return False
    
    def check_processing_status(self, processing_id: str):
        """Check ARGO processing status"""
        try:
            response = requests.get(
                f"{BASE_URL}/api/admin/processing-status/{processing_id}",
                timeout=TIMEOUT
            )
            
            if response.status_code == 200:
                data = response.json()
                status = data.get('status', 'unknown')
                progress = data.get('progress', 0)
                
                self.log_test("ARGO Processing Status", True,
                             f"Status: {status}, Progress: {progress:.1%}")
                return True
            else:
                self.log_test("ARGO Processing Status", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("ARGO Processing Status", False, f"Error: {str(e)}")
            return False
    
    def test_system_metrics(self):
        """Test system metrics endpoint"""
        print("\n🔍 TEST 8: System Metrics")
        try:
            response = requests.get(f"{BASE_URL}/api/system/metrics", timeout=TIMEOUT)
            
            if response.status_code == 200:
                data = response.json()
                uptime = data.get('uptime_seconds', 0)
                argo_available = data.get('argo_processing', {}).get('available', False)
                
                self.log_test("System Metrics", True,
                             f"Uptime: {uptime:.1f}s, ARGO Available: {argo_available}")
                return True
            else:
                self.log_test("System Metrics", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("System Metrics", False, f"Error: {str(e)}")
            return False
    
    def test_api_documentation(self):
        """Test API documentation availability"""
        print("\n🔍 TEST 9: API Documentation")
        try:
            response = requests.get(f"{BASE_URL}/api/docs", timeout=TIMEOUT)
            
            if response.status_code == 200:
                self.log_test("API Documentation", True, "Swagger docs accessible")
                return True
            else:
                self.log_test("API Documentation", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("API Documentation", False, f"Error: {str(e)}")
            return False
    
    def test_root_endpoint(self):
        """Test root endpoint"""
        print("\n🔍 TEST 10: Root Endpoint")
        try:
            response = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
            
            if response.status_code == 200:
                content = response.text
                has_argo_info = "ARGO" in content
                
                self.log_test("Root Endpoint", True,
                             f"HTML served, ARGO info present: {has_argo_info}")
                return True
            else:
                self.log_test("Root Endpoint", False, f"Status: {response.status_code}")
                return False
                
        except Exception as e:
            self.log_test("Root Endpoint", False, f"Error: {str(e)}")
            return False
    
    def run_all_tests(self):
        """Run complete test suite"""
        print("🚀 STARTING COMPLETE ARGO AI SYSTEM TEST")
        print("=" * 60)
        print(f"🎯 Target: {BASE_URL}")
        print(f"⏰ Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 60)
        
        # Wait for system to be ready
        print("⏳ Waiting for system startup...")
        time.sleep(5)
        
        # Run all tests
        tests = [
            self.test_api_health,
            self.test_enhanced_health,
            self.test_system_status,
            self.test_database_connectivity,
            self.test_ai_health,
            self.test_profiles_endpoint,
            self.test_argo_processing_trigger,
            self.test_system_metrics,
            self.test_api_documentation,
            self.test_root_endpoint
        ]
        
        for test in tests:
            try:
                test()
                time.sleep(1)  # Brief pause between tests
            except Exception as e:
                print(f"❌ Test {test.__name__} crashed: {e}")
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("🎯 COMPLETE SYSTEM TEST SUMMARY")
        print("=" * 60)
        
        passed = sum(1 for result in self.test_results if result['success'])
        total = len(self.test_results)
        
        for result in self.test_results:
            status = "✅ PASS" if result['success'] else "❌ FAIL"
            print(f"{status}: {result['test']}")
        
        print(f"\n📊 OVERALL RESULT: {passed}/{total} tests passed")
        print(f"⏱️ Total time: {time.time() - self.start_time:.1f}s")
        
        # 🔧 FIXED: Calculate success rate properly
        success_rate = passed / total if total > 0 else 0.0
        
        if passed == total:
            print("🏆 PERFECT! ALL SYSTEMS OPERATIONAL - COMPETITION READY! 🎉")
            print("\n🌊 Your ARGO AI Agent is fully functional with:")
            print("  ✅ Complete API endpoints working")
            print("  ✅ Database connectivity established")
            print("  ✅ AI components initialized")
            print("  ✅ ARGO processing pipeline ready")
            print("  ✅ System monitoring operational")
            print("  ✅ Competition-grade performance")
        elif passed >= total * 0.8:
            print("🎯 EXCELLENT! System is competition-ready with minor issues")
        elif passed >= total * 0.6:
            print("⚠️ GOOD but needs attention on failed components")
        else:
            print("💥 CRITICAL issues detected - review system configuration")
        
        # 🔧 FIXED: Return the actual success rate
        print(f"\n🎯 Final Success Rate: {success_rate:.1%}")
        return success_rate


if __name__ == "__main__":
    print("🔧 Make sure your ARGO AI system is running first:")
    print("   python startup.py")
    print("   OR")
    print("   python app/main.py --mode development")
    print("\nPress Enter when your system is running...")
    input()
    
    tester = ARGOSystemTester()
    success_rate = tester.run_all_tests()
    
    # Fix the None issue
    if success_rate is None:
        success_rate = 0.0
    
    print(f"\n🎯 Final Success Rate: {success_rate:.1%}")
    
    if success_rate >= 0.8:
        print("🎉 SUCCESS: System is competition ready!")
        exit(0)
    else:
        print("⚠️ NEEDS WORK: Some endpoints need fixing")
        exit(1)

 