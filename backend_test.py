#!/usr/bin/env python3

import requests
import json
from datetime import datetime, timezone, timedelta
import os
import asyncio
import uuid
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import pymongo

# Load environment variables
load_dotenv('/app/frontend/.env')
load_dotenv('/app/backend/.env')

# Get backend URL from environment
BACKEND_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', 'https://investor-feed-2.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

# MongoDB setup
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'startup_connect')

class BackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 10
        self.test_results = []
        self.db_client = None
        self.db = None
        self.test_users = {}
        self.test_posts = {}
        self.test_connections = {}
        
    def log_result(self, test_name, success, message, status_code=None):
        result = {
            'test': test_name,
            'success': success,
            'message': message,
            'status_code': status_code,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}: {message}")
        if status_code:
            print(f"    Status Code: {status_code}")
    
    def test_root_endpoint(self):
        """Test GET /api/ - Hello World endpoint"""
        try:
            response = self.session.get(f"{API_BASE}/")
            
            if response.status_code == 404:
                self.log_result(
                    "Root Endpoint", 
                    False, 
                    "Root endpoint /api/ not found - endpoint not implemented yet",
                    response.status_code
                )
                return False
            elif response.status_code == 200:
                try:
                    data = response.json()
                    if data.get("message") == "Hello World":
                        self.log_result(
                            "Root Endpoint",
                            True,
                            "Root endpoint working correctly",
                            response.status_code
                        )
                        return True
                    else:
                        self.log_result(
                            "Root Endpoint",
                            False,
                            f"Unexpected response: {data}",
                            response.status_code
                        )
                        return False
                except json.JSONDecodeError:
                    self.log_result(
                        "Root Endpoint",
                        False,
                        "Invalid JSON response",
                        response.status_code
                    )
                    return False
            else:
                self.log_result(
                    "Root Endpoint",
                    False,
                    f"Unexpected status code: {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Root Endpoint",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_search_users_unauthorized(self):
        """Test GET /api/search/users without authentication"""
        try:
            response = self.session.get(f"{API_BASE}/search/users", params={"query": "test"})
            
            if response.status_code == 401:
                self.log_result(
                    "Search Users (Unauthorized)",
                    True,
                    "Correctly returns 401 for unauthenticated request",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Search Users (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Search Users (Unauthorized)",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_get_posts_unauthorized(self):
        """Test GET /api/posts without authentication"""
        try:
            response = self.session.get(f"{API_BASE}/posts")
            
            if response.status_code == 401:
                self.log_result(
                    "Get Posts (Unauthorized)",
                    True,
                    "Correctly returns 401 for unauthenticated request",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Get Posts (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Get Posts (Unauthorized)",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_auth_endpoints(self):
        """Test authentication endpoints structure"""
        try:
            # Test auth/me without session
            response = self.session.get(f"{API_BASE}/auth/me")
            if response.status_code == 401:
                self.log_result(
                    "Auth Me (Unauthorized)",
                    True,
                    "Auth endpoint correctly rejects unauthorized requests",
                    response.status_code
                )
            else:
                self.log_result(
                    "Auth Me (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
            
            # Test auth/session endpoint structure (POST)
            response = self.session.post(f"{API_BASE}/auth/session", json={})
            if response.status_code in [400, 422]:  # Bad request or validation error
                self.log_result(
                    "Auth Session Structure",
                    True,
                    "Auth session endpoint exists and validates input",
                    response.status_code
                )
            else:
                self.log_result(
                    "Auth Session Structure",
                    False,
                    f"Unexpected response from auth/session: {response.status_code}",
                    response.status_code
                )
                return False
                
            return True
                
        except Exception as e:
            self.log_result(
                "Auth Endpoints",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_profile_endpoints(self):
        """Test profile endpoints without auth"""
        try:
            # Test profile setup
            response = self.session.post(f"{API_BASE}/profile/setup", json={
                "profile_type": "startup",
                "startup_name": "Test Startup"
            })
            
            if response.status_code == 401:
                self.log_result(
                    "Profile Setup (Unauthorized)",
                    True,
                    "Profile endpoints correctly require authentication",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Profile Setup (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Profile Endpoints",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_connection_endpoints(self):
        """Test connection endpoints without auth"""
        try:
            # Test get connections
            response = self.session.get(f"{API_BASE}/connections")
            
            if response.status_code == 401:
                self.log_result(
                    "Connections (Unauthorized)",
                    True,
                    "Connection endpoints correctly require authentication",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Connections (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Connection Endpoints",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_message_endpoints(self):
        """Test message endpoints without auth"""
        try:
            # Test get conversations
            response = self.session.get(f"{API_BASE}/conversations")
            
            if response.status_code == 401:
                self.log_result(
                    "Messages (Unauthorized)",
                    True,
                    "Message endpoints correctly require authentication",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Messages (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Message Endpoints",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_notification_endpoints(self):
        """Test notification endpoints without auth"""
        try:
            # Test get notifications
            response = self.session.get(f"{API_BASE}/notifications")
            
            if response.status_code == 401:
                self.log_result(
                    "Notifications (Unauthorized)",
                    True,
                    "Notification endpoints correctly require authentication",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Notifications (Unauthorized)",
                    False,
                    f"Expected 401 but got {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Notification Endpoints",
                False,
                f"Connection error: {str(e)}",
                None
            )
            return False
    
    def test_server_health(self):
        """Test if server is responding at all"""
        try:
            # Try to hit the base URL to see if server is running
            response = self.session.get(BACKEND_URL, timeout=5)
            
            if response.status_code == 200:
                self.log_result(
                    "Server Health",
                    True,
                    "Backend server is responding",
                    response.status_code
                )
                return True
            elif response.status_code == 404:
                # This is actually fine - server is running but no root route
                self.log_result(
                    "Server Health",
                    True,
                    "Backend server is running (404 on root is expected)",
                    response.status_code
                )
                return True
            else:
                self.log_result(
                    "Server Health",
                    False,
                    f"Server responding but with unexpected status: {response.status_code}",
                    response.status_code
                )
                return False
                
        except Exception as e:
            self.log_result(
                "Server Health",
                False,
                f"Server not responding: {str(e)}",
                None
            )
            return False
    
    def run_all_tests(self):
        """Run all backend tests"""
        print(f"🚀 Starting Backend API Tests")
        print(f"🔗 Backend URL: {API_BASE}")
        print("=" * 60)
        
        # Start with server health check
        if not self.test_server_health():
            print("❌ Server is not responding. Stopping tests.")
            return False
        
        # Run all tests
        tests = [
            self.test_root_endpoint,
            self.test_search_users_unauthorized,
            self.test_get_posts_unauthorized,
            self.test_auth_endpoints,
            self.test_profile_endpoints,
            self.test_connection_endpoints,
            self.test_message_endpoints,
            self.test_notification_endpoints
        ]
        
        all_passed = True
        
        for test in tests:
            try:
                result = test()
                if not result:
                    all_passed = False
            except Exception as e:
                print(f"❌ Test {test.__name__} failed with exception: {str(e)}")
                all_passed = False
        
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        passed = len([r for r in self.test_results if r['success']])
        failed = len([r for r in self.test_results if not r['success']])
        
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {passed/(passed+failed)*100:.1f}%")
        
        if failed > 0:
            print("\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result['success']:
                    print(f"  • {result['test']}: {result['message']}")
        
        return all_passed

if __name__ == "__main__":
    tester = BackendTester()
    success = tester.run_all_tests()
    
    if success:
        print("\n🎉 All tests passed!")
    else:
        print("\n⚠️  Some tests failed. Check the details above.")