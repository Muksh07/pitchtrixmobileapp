#!/usr/bin/env python3

import requests
import json
from datetime import datetime, timezone, timedelta
import os
import uuid
from dotenv import load_dotenv
import pymongo
from pymongo import MongoClient

# Load environment variables
load_dotenv('/app/frontend/.env')
load_dotenv('/app/backend/.env')

# Get backend URL from environment
BACKEND_URL = os.environ.get('EXPO_PUBLIC_BACKEND_URL', 'https://investor-feed-2.preview.emergentagent.com')
API_BASE = f"{BACKEND_URL}/api"

# MongoDB setup
MONGO_URL = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')
DB_NAME = os.environ.get('DB_NAME', 'startup_connect')

class ComprehensiveBackendTester:
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 15
        self.test_results = []
        self.db_client = None
        self.db = None
        self.test_users = {}
        self.test_sessions = {}
        self.test_posts = {}
        self.test_connections = {}
        
    def log_result(self, test_name, success, message, status_code=None, details=None):
        result = {
            'test': test_name,
            'success': success,
            'message': message,
            'status_code': status_code,
            'details': details,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} - {test_name}: {message}")
        if status_code:
            print(f"    Status Code: {status_code}")
        if details and not success:
            print(f"    Details: {details}")
    
    def setup_mongodb_connection(self):
        """Setup MongoDB connection and prepare test data"""
        try:
            self.db_client = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)
            # Test connection
            self.db_client.admin.command('ismaster')
            self.db = self.db_client[DB_NAME]
            
            self.log_result(
                "MongoDB Connection",
                True,
                "Successfully connected to MongoDB"
            )
            return True
        except Exception as e:
            self.log_result(
                "MongoDB Connection",
                False,
                f"Failed to connect to MongoDB: {str(e)}"
            )
            return False
    
    def create_test_users_and_sessions(self):
        """Create test users and sessions in MongoDB"""
        try:
            # Clear existing test data
            self.db.users.delete_many({"email": {"$regex": "^test.*@example\\.com$"}})
            self.db.user_sessions.delete_many({})
            
            # Create test startup user
            startup_user_id = f"user_{uuid.uuid4().hex[:12]}"
            startup_session_token = f"session_{uuid.uuid4().hex[:16]}"
            
            startup_user = {
                "user_id": startup_user_id,
                "email": "test.startup@example.com",
                "name": "Test Startup Founder",
                "picture": None,
                "profile_type": "startup",
                "designation": "CEO",
                "startup_name": "TechCorp",
                "industry": "Technology", 
                "problem_statement": "Solving tech problems",
                "solution": "Innovative tech solutions",
                "business_model": "SaaS",
                "funding_required": 500000.0,
                "funding_stage": "Series A",
                "bio": "Passionate entrepreneur",
                "location": "San Francisco",
                "created_at": datetime.now(timezone.utc)
            }
            
            startup_session = {
                "user_id": startup_user_id,
                "session_token": startup_session_token,
                "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
                "created_at": datetime.now(timezone.utc)
            }
            
            # Create test investor user  
            investor_user_id = f"user_{uuid.uuid4().hex[:12]}"
            investor_session_token = f"session_{uuid.uuid4().hex[:16]}"
            
            investor_user = {
                "user_id": investor_user_id,
                "email": "test.investor@example.com",
                "name": "Test Investor",
                "picture": None,
                "profile_type": "investor",
                "firm_name": "Venture Capital Firm",
                "investment_capacity_min": 100000.0,
                "investment_capacity_max": 2000000.0,
                "industry_focus": ["Technology", "Healthcare"],
                "geographic_preference": "North America",
                "previous_investments": "50+ investments in tech startups",
                "bio": "Experienced investor",
                "location": "New York",
                "created_at": datetime.now(timezone.utc)
            }
            
            investor_session = {
                "user_id": investor_user_id,
                "session_token": investor_session_token,
                "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
                "created_at": datetime.now(timezone.utc)
            }
            
            # Insert users and sessions
            self.db.users.insert_one(startup_user)
            self.db.users.insert_one(investor_user)
            self.db.user_sessions.insert_one(startup_session)
            self.db.user_sessions.insert_one(investor_session)
            
            # Store references
            self.test_users = {
                'startup': {
                    'user_id': startup_user_id,
                    'session_token': startup_session_token,
                    'data': startup_user
                },
                'investor': {
                    'user_id': investor_user_id,
                    'session_token': investor_session_token,
                    'data': investor_user
                }
            }
            
            self.log_result(
                "Test Data Creation",
                True,
                f"Created test users and sessions. Startup: {startup_user_id}, Investor: {investor_user_id}"
            )
            return True
            
        except Exception as e:
            self.log_result(
                "Test Data Creation", 
                False,
                f"Failed to create test data: {str(e)}"
            )
            return False
    
    def test_auth_me(self):
        """Test GET /api/auth/me with Bearer token"""
        for user_type, user_data in self.test_users.items():
            try:
                headers = {
                    'Authorization': f'Bearer {user_data["session_token"]}',
                    'Content-Type': 'application/json'
                }
                
                response = self.session.get(f"{API_BASE}/auth/me", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    expected_user_id = user_data["user_id"]
                    
                    if data.get('user_id') == expected_user_id:
                        self.log_result(
                            f"Auth Me ({user_type})",
                            True,
                            f"Successfully authenticated {user_type} user",
                            response.status_code
                        )
                    else:
                        self.log_result(
                            f"Auth Me ({user_type})",
                            False,
                            f"Returned wrong user data. Expected {expected_user_id}, got {data.get('user_id')}",
                            response.status_code
                        )
                else:
                    self.log_result(
                        f"Auth Me ({user_type})",
                        False,
                        f"Authentication failed",
                        response.status_code,
                        response.text
                    )
            except Exception as e:
                self.log_result(
                    f"Auth Me ({user_type})",
                    False,
                    f"Request failed: {str(e)}"
                )
    
    def test_profile_setup(self):
        """Test POST /api/profile/setup"""
        # Test updating startup profile
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            profile_update = {
                "profile_type": "startup",
                "startup_name": "Updated TechCorp",
                "industry": "AI/ML",
                "funding_required": 750000.0,
                "bio": "Updated bio for startup"
            }
            
            response = self.session.post(
                f"{API_BASE}/profile/setup",
                json=profile_update,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('startup_name') == "Updated TechCorp":
                    self.log_result(
                        "Profile Setup",
                        True,
                        "Successfully updated startup profile",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Profile Setup",
                        False,
                        "Profile not updated correctly",
                        response.status_code,
                        data
                    )
            else:
                self.log_result(
                    "Profile Setup",
                    False,
                    "Profile setup failed",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Profile Setup",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_profile(self):
        """Test GET /api/profile/{user_id}"""
        startup_data = self.test_users['startup']
        investor_data = self.test_users['investor']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            # Investor getting startup profile
            response = self.session.get(
                f"{API_BASE}/profile/{startup_data['user_id']}", 
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('user_id') == startup_data['user_id']:
                    self.log_result(
                        "Get Profile",
                        True,
                        "Successfully retrieved user profile",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Profile",
                        False,
                        "Retrieved wrong profile",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Profile",
                    False,
                    "Failed to get profile",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Profile", 
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_create_post(self):
        """Test POST /api/posts"""
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            post_data = {
                "content": "Excited to share our latest product update! We've built an AI-powered solution that helps startups connect with the right investors.",
                "post_type": "update", 
                "industry": "AI/ML",
                "funding_stage": "Series A"
            }
            
            response = self.session.post(
                f"{API_BASE}/posts",
                json=post_data,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                post_id = data.get('post_id')
                
                if post_id and data.get('user_id') == startup_data['user_id']:
                    self.test_posts['startup_post'] = {
                        'post_id': post_id,
                        'user_id': startup_data['user_id']
                    }
                    self.log_result(
                        "Create Post",
                        True,
                        f"Successfully created post: {post_id}",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Create Post",
                        False,
                        "Post created but data is incorrect",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Create Post",
                    False,
                    "Failed to create post",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Create Post",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_posts(self):
        """Test GET /api/posts"""
        investor_data = self.test_users['investor']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(f"{API_BASE}/posts", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                
                if isinstance(data, list):
                    self.log_result(
                        "Get Posts",
                        True,
                        f"Successfully retrieved {len(data)} posts",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Posts",
                        False,
                        "Posts endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Posts",
                    False,
                    "Failed to get posts",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Posts",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_like_post(self):
        """Test POST /api/posts/{post_id}/like"""
        if not self.test_posts.get('startup_post'):
            self.log_result("Like Post", False, "No test post available to like")
            return
            
        investor_data = self.test_users['investor']
        post_id = self.test_posts['startup_post']['post_id']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.post(
                f"{API_BASE}/posts/{post_id}/like",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'liked' in data:
                    self.log_result(
                        "Like Post",
                        True,
                        f"Successfully {'liked' if data['liked'] else 'unliked'} post",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Like Post",
                        False,
                        "Like response missing 'liked' field",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Like Post",
                    False,
                    "Failed to like post",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Like Post",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_create_comment(self):
        """Test POST /api/posts/{post_id}/comments"""
        if not self.test_posts.get('startup_post'):
            self.log_result("Create Comment", False, "No test post available to comment on")
            return
            
        investor_data = self.test_users['investor']
        post_id = self.test_posts['startup_post']['post_id']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            comment_data = {
                "content": "This looks very promising! I'd love to learn more about your traction and business model."
            }
            
            response = self.session.post(
                f"{API_BASE}/posts/{post_id}/comments",
                json=comment_data,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('post_id') == post_id and data.get('user_id') == investor_data['user_id']:
                    self.log_result(
                        "Create Comment",
                        True,
                        f"Successfully created comment: {data.get('comment_id')}",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Create Comment",
                        False,
                        "Comment created but data is incorrect",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Create Comment",
                    False,
                    "Failed to create comment",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Create Comment",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_comments(self):
        """Test GET /api/posts/{post_id}/comments"""
        if not self.test_posts.get('startup_post'):
            self.log_result("Get Comments", False, "No test post available")
            return
            
        startup_data = self.test_users['startup']
        post_id = self.test_posts['startup_post']['post_id']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(
                f"{API_BASE}/posts/{post_id}/comments",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Get Comments",
                        True,
                        f"Successfully retrieved {len(data)} comments",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Comments",
                        False,
                        "Comments endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Comments",
                    False,
                    "Failed to get comments",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Comments",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_connection_request(self):
        """Test POST /api/connections/request/{receiver_id}"""
        investor_data = self.test_users['investor']
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.post(
                f"{API_BASE}/connections/request/{startup_data['user_id']}",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                connection_id = data.get('connection_id')
                
                if connection_id:
                    self.test_connections['investor_to_startup'] = {
                        'connection_id': connection_id,
                        'requester_id': investor_data['user_id'],
                        'receiver_id': startup_data['user_id']
                    }
                    self.log_result(
                        "Connection Request",
                        True,
                        f"Successfully sent connection request: {connection_id}",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Connection Request",
                        False,
                        "Connection request created but no ID returned",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Connection Request",
                    False,
                    "Failed to send connection request",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Connection Request",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_connections(self):
        """Test GET /api/connections"""
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(f"{API_BASE}/connections", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Get Connections",
                        True,
                        f"Successfully retrieved {len(data)} connections",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Connections",
                        False,
                        "Connections endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Connections",
                    False,
                    "Failed to get connections",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Connections",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_accept_connection(self):
        """Test POST /api/connections/{connection_id}/accept"""
        if not self.test_connections.get('investor_to_startup'):
            self.log_result("Accept Connection", False, "No test connection available")
            return
            
        startup_data = self.test_users['startup']
        connection_id = self.test_connections['investor_to_startup']['connection_id']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.post(
                f"{API_BASE}/connections/{connection_id}/accept",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('message') == "Connection accepted":
                    self.log_result(
                        "Accept Connection",
                        True,
                        "Successfully accepted connection",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Accept Connection",
                        False,
                        "Unexpected response message",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Accept Connection",
                    False,
                    "Failed to accept connection",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Accept Connection",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_send_message(self):
        """Test POST /api/messages"""
        investor_data = self.test_users['investor']
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            message_data = {
                "receiver_id": startup_data['user_id'],
                "content": "Hi! I'm very interested in your startup. Could we set up a call to discuss potential investment opportunities?"
            }
            
            response = self.session.post(
                f"{API_BASE}/messages",
                json=message_data,
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('sender_id') == investor_data['user_id'] and data.get('receiver_id') == startup_data['user_id']:
                    self.log_result(
                        "Send Message",
                        True,
                        f"Successfully sent message: {data.get('message_id')}",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Send Message",
                        False,
                        "Message sent but data is incorrect",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Send Message",
                    False,
                    "Failed to send message",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Send Message",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_messages(self):
        """Test GET /api/messages/{other_user_id}"""
        startup_data = self.test_users['startup']
        investor_data = self.test_users['investor']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(
                f"{API_BASE}/messages/{investor_data['user_id']}",
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Get Messages",
                        True,
                        f"Successfully retrieved {len(data)} messages",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Messages",
                        False,
                        "Messages endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Messages",
                    False,
                    "Failed to get messages",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Messages",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_conversations(self):
        """Test GET /api/conversations"""
        investor_data = self.test_users['investor']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(f"{API_BASE}/conversations", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Get Conversations",
                        True,
                        f"Successfully retrieved {len(data)} conversations",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Conversations",
                        False,
                        "Conversations endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Conversations",
                    False,
                    "Failed to get conversations",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Conversations",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_get_notifications(self):
        """Test GET /api/notifications"""
        startup_data = self.test_users['startup']
        
        try:
            headers = {
                'Authorization': f'Bearer {startup_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(f"{API_BASE}/notifications", headers=headers)
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Get Notifications",
                        True,
                        f"Successfully retrieved {len(data)} notifications",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Get Notifications",
                        False,
                        "Notifications endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Get Notifications",
                    False,
                    "Failed to get notifications",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Get Notifications",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_search_users(self):
        """Test GET /api/search/users?query=test"""
        investor_data = self.test_users['investor']
        
        try:
            headers = {
                'Authorization': f'Bearer {investor_data["session_token"]}',
                'Content-Type': 'application/json'
            }
            
            response = self.session.get(
                f"{API_BASE}/search/users",
                params={"query": "test"},
                headers=headers
            )
            
            if response.status_code == 200:
                data = response.json()
                if isinstance(data, list):
                    self.log_result(
                        "Search Users",
                        True,
                        f"Successfully searched users, found {len(data)} results",
                        response.status_code
                    )
                else:
                    self.log_result(
                        "Search Users",
                        False,
                        "Search endpoint returned non-list response",
                        response.status_code
                    )
            else:
                self.log_result(
                    "Search Users",
                    False,
                    "Failed to search users",
                    response.status_code,
                    response.text
                )
        except Exception as e:
            self.log_result(
                "Search Users",
                False,
                f"Request failed: {str(e)}"
            )
    
    def test_server_health(self):
        """Test if server is responding"""
        try:
            response = self.session.get(f"{API_BASE}/", timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data.get("message") == "Hello World":
                    self.log_result(
                        "Server Health",
                        True,
                        "Backend server is healthy and responding correctly",
                        response.status_code
                    )
                    return True
            
            self.log_result(
                "Server Health",
                False,
                f"Server responding but with unexpected response",
                response.status_code
            )
            return False
            
        except Exception as e:
            self.log_result(
                "Server Health",
                False,
                f"Server not responding: {str(e)}"
            )
            return False
    
    def cleanup_test_data(self):
        """Clean up test data from MongoDB"""
        try:
            if self.db:
                # Delete test users and related data
                self.db.users.delete_many({"email": {"$regex": "^test.*@example\\.com$"}})
                self.db.user_sessions.delete_many({})
                self.db.posts.delete_many({"user_id": {"$in": [user["user_id"] for user in self.test_users.values()]}})
                self.db.comments.delete_many({"user_id": {"$in": [user["user_id"] for user in self.test_users.values()]}})
                self.db.connections.delete_many({"$or": [
                    {"requester_id": {"$in": [user["user_id"] for user in self.test_users.values()]}},
                    {"receiver_id": {"$in": [user["user_id"] for user in self.test_users.values()]}}
                ]})
                self.db.messages.delete_many({"$or": [
                    {"sender_id": {"$in": [user["user_id"] for user in self.test_users.values()]}},
                    {"receiver_id": {"$in": [user["user_id"] for user in self.test_users.values()]}}
                ]})
                self.db.notifications.delete_many({"user_id": {"$in": [user["user_id"] for user in self.test_users.values()]}})
                
                self.log_result("Cleanup", True, "Successfully cleaned up test data")
            
            if self.db_client:
                self.db_client.close()
                
        except Exception as e:
            self.log_result("Cleanup", False, f"Cleanup failed: {str(e)}")
    
    def run_all_tests(self):
        """Run comprehensive backend API tests"""
        print(f"🚀 Starting Comprehensive Backend API Tests")
        print(f"🔗 Backend URL: {API_BASE}")
        print(f"🗄️  MongoDB: {MONGO_URL}")
        print("=" * 80)
        
        # Setup
        if not self.test_server_health():
            print("❌ Server health check failed. Stopping tests.")
            return False
        
        if not self.setup_mongodb_connection():
            print("❌ MongoDB connection failed. Stopping tests.")
            return False
            
        if not self.create_test_users_and_sessions():
            print("❌ Test data creation failed. Stopping tests.")
            return False
        
        # Run all tests in sequence
        test_methods = [
            self.test_auth_me,
            self.test_profile_setup,
            self.test_get_profile,
            self.test_create_post,
            self.test_get_posts,
            self.test_like_post,
            self.test_create_comment,
            self.test_get_comments,
            self.test_connection_request,
            self.test_get_connections,
            self.test_accept_connection,
            self.test_send_message,
            self.test_get_messages,
            self.test_get_conversations,
            self.test_get_notifications,
            self.test_search_users
        ]
        
        print("\n📋 Running Authentication & CRUD Tests...")
        print("-" * 80)
        
        for test_method in test_methods:
            try:
                test_method()
            except Exception as e:
                print(f"❌ Test {test_method.__name__} failed with exception: {str(e)}")
        
        # Cleanup
        self.cleanup_test_data()
        
        # Results summary
        print("\n" + "=" * 80)
        print("📊 COMPREHENSIVE TEST RESULTS")
        print("=" * 80)
        
        passed = len([r for r in self.test_results if r['success']])
        failed = len([r for r in self.test_results if not r['success']])
        total = passed + failed
        
        print(f"✅ Passed: {passed}")
        print(f"❌ Failed: {failed}")
        print(f"📈 Success Rate: {passed/total*100:.1f}%")
        
        if failed > 0:
            print(f"\n🔍 FAILED TESTS ({failed}):")
            print("-" * 40)
            for result in self.test_results:
                if not result['success']:
                    print(f"  ❌ {result['test']}")
                    print(f"     {result['message']}")
                    if result['status_code']:
                        print(f"     Status: {result['status_code']}")
                    if result['details']:
                        print(f"     Details: {result['details']}")
                    print()
        
        # Critical issues summary
        critical_issues = []
        for result in self.test_results:
            if not result['success']:
                test_name = result['test']
                if any(keyword in test_name.lower() for keyword in ['auth', 'connection', 'mongodb', 'server']):
                    critical_issues.append(result)
        
        if critical_issues:
            print(f"🚨 CRITICAL ISSUES ({len(critical_issues)}):")
            print("-" * 40)
            for issue in critical_issues:
                print(f"  🔥 {issue['test']}: {issue['message']}")
            print()
        
        return failed == 0

if __name__ == "__main__":
    tester = ComprehensiveBackendTester()
    success = tester.run_all_tests()
    
    if success:
        print("🎉 All tests passed! Backend is fully functional.")
    else:
        print("⚠️  Some tests failed. Please review the issues above.")