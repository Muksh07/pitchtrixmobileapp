from fastapi import FastAPI, APIRouter, HTTPException, Cookie, Response, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
import uuid
from datetime import datetime, timezone, timedelta
import httpx
import socketio

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ.get('DB_NAME', 'startup_connect')]

# Socket.IO setup
sio = socketio.AsyncServer(
    async_mode='asgi',
    cors_allowed_origins='*',
    logger=True,
    engineio_logger=True
)

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============= MODELS =============

class User(BaseModel):
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    profile_type: Optional[Literal["startup", "investor"]] = None
    # Startup fields
    designation: Optional[str] = None
    startup_name: Optional[str] = None
    industry: Optional[str] = None
    problem_statement: Optional[str] = None
    solution: Optional[str] = None
    business_model: Optional[str] = None
    funding_required: Optional[float] = None
    funding_stage: Optional[str] = None
    pitch_deck_base64: Optional[str] = None
    # Investor fields
    firm_name: Optional[str] = None
    investment_capacity_min: Optional[float] = None
    investment_capacity_max: Optional[float] = None
    industry_focus: Optional[List[str]] = []
    geographic_preference: Optional[str] = None
    previous_investments: Optional[str] = None
    # Common
    bio: Optional[str] = None
    location: Optional[str] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ProfileSetup(BaseModel):
    profile_type: Literal["startup", "investor"]
    designation: Optional[str] = None
    startup_name: Optional[str] = None
    industry: Optional[str] = None
    problem_statement: Optional[str] = None
    solution: Optional[str] = None
    business_model: Optional[str] = None
    funding_required: Optional[float] = None
    funding_stage: Optional[str] = None
    pitch_deck_base64: Optional[str] = None
    firm_name: Optional[str] = None
    investment_capacity_min: Optional[float] = None
    investment_capacity_max: Optional[float] = None
    industry_focus: Optional[List[str]] = []
    geographic_preference: Optional[str] = None
    previous_investments: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None

class Post(BaseModel):
    post_id: str = Field(default_factory=lambda: f"post_{uuid.uuid4().hex[:12]}")
    user_id: str
    content: str
    post_type: Literal["idea", "pitch", "update", "question"]
    images: Optional[List[str]] = []  # Base64 images
    video_base64: Optional[str] = None
    industry: Optional[str] = None
    funding_stage: Optional[str] = None
    likes: List[str] = []  # user_ids who liked
    comments_count: int = 0
    shares_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PostCreate(BaseModel):
    content: str
    post_type: Literal["idea", "pitch", "update", "question"]
    images: Optional[List[str]] = []
    video_base64: Optional[str] = None
    industry: Optional[str] = None
    funding_stage: Optional[str] = None

class Comment(BaseModel):
    comment_id: str = Field(default_factory=lambda: f"comment_{uuid.uuid4().hex[:12]}")
    post_id: str
    user_id: str
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class CommentCreate(BaseModel):
    content: str

class Connection(BaseModel):
    connection_id: str = Field(default_factory=lambda: f"conn_{uuid.uuid4().hex[:12]}")
    requester_id: str
    receiver_id: str
    status: Literal["pending", "accepted", "rejected"] = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class Message(BaseModel):
    message_id: str = Field(default_factory=lambda: f"msg_{uuid.uuid4().hex[:12]}")
    sender_id: str
    receiver_id: str
    content: str
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MessageCreate(BaseModel):
    receiver_id: str
    content: str

class Notification(BaseModel):
    notification_id: str = Field(default_factory=lambda: f"notif_{uuid.uuid4().hex[:12]}")
    user_id: str
    type: Literal["connection_request", "connection_accepted", "like", "comment", "message"]
    content: str
    related_user_id: Optional[str] = None
    related_post_id: Optional[str] = None
    read: bool = False
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ============= AUTH HELPER =============

# Root endpoint
@api_router.get("/")
async def root():
    """Root endpoint - Hello World"""
    return {"message": "Hello World"}

async def get_current_user(
    request: Request,
    session_token: Optional[str] = Cookie(None)
) -> User:
    """Get current authenticated user from session token (cookie or header)"""
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    
    # Try cookie first, then Authorization header
    token = session_token
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "")
    
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    
    # Find session in database
    session_doc = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session_doc:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    # Check expiry
    expires_at = session_doc["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")
    
    # Get user
    user_doc = await db.users.find_one({"user_id": session_doc["user_id"]}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return User(**user_doc)

# ============= AUTH ROUTES =============

@api_router.post("/auth/session")
async def create_session(request: Request, response: Response):
    """Exchange session_id for user data and session_token"""
    # REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
    
    body = await request.json()
    session_id = body.get("session_id")
    
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id required")
    
    # Call Emergent Auth API
    async with httpx.AsyncClient() as client:
        try:
            response_data = await client.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id},
                timeout=10.0
            )
            response_data.raise_for_status()
            auth_data = response_data.json()
        except Exception as e:
            logger.error(f"Auth API error: {e}")
            raise HTTPException(status_code=401, detail="Invalid session_id")
    
    # Create or update user
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    existing_user = await db.users.find_one({"email": auth_data["email"]}, {"_id": 0})
    
    if existing_user:
        user_id = existing_user["user_id"]
        # Update user info
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {
                "name": auth_data["name"],
                "picture": auth_data.get("picture")
            }}
        )
    else:
        # Create new user
        new_user = User(
            user_id=user_id,
            email=auth_data["email"],
            name=auth_data["name"],
            picture=auth_data.get("picture")
        )
        await db.users.insert_one(new_user.dict())
    
    # Create session
    session_token = auth_data["session_token"]
    await db.user_sessions.insert_one({
        "user_id": user_id,
        "session_token": session_token,
        "expires_at": datetime.now(timezone.utc) + timedelta(days=7),
        "created_at": datetime.now(timezone.utc)
    })
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=7 * 24 * 60 * 60,
        path="/"
    )
    
    # Get full user data
    user_doc = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    return User(**user_doc)

@api_router.get("/auth/me")
async def get_me(request: Request, session_token: Optional[str] = Cookie(None)):
    """Get current user info"""
    user = await get_current_user(request, session_token)
    return user

@api_router.post("/auth/logout")
async def logout(request: Request, response: Response, session_token: Optional[str] = Cookie(None)):
    """Logout user"""
    token = session_token
    if not token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.replace("Bearer ", "")
    
    if token:
        await db.user_sessions.delete_one({"session_token": token})
    
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out"}

# ============= PROFILE ROUTES =============

@api_router.post("/profile/setup")
async def setup_profile(
    profile_data: ProfileSetup,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Setup user profile (startup or investor)"""
    user = await get_current_user(request, session_token)
    
    # Update user profile
    update_data = profile_data.dict(exclude_unset=True)
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$set": update_data}
    )
    
    # Get updated user
    updated_user = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    return User(**updated_user)

@api_router.get("/profile/{user_id}")
async def get_profile(
    user_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Get user profile by ID"""
    await get_current_user(request, session_token)  # Ensure authenticated
    
    user_doc = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    if not user_doc:
        raise HTTPException(status_code=404, detail="User not found")
    
    return User(**user_doc)

# ============= POST ROUTES =============

@api_router.post("/posts", response_model=Post)
async def create_post(
    post_data: PostCreate,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Create a new post"""
    user = await get_current_user(request, session_token)
    
    post = Post(
        user_id=user.user_id,
        **post_data.dict()
    )
    
    await db.posts.insert_one(post.dict())
    return post

@api_router.get("/posts", response_model=List[Post])
async def get_feed(
    request: Request,
    session_token: Optional[str] = Cookie(None),
    skip: int = 0,
    limit: int = 20,
    profile_type: Optional[str] = None,
    industry: Optional[str] = None
):
    """Get posts feed with filters"""
    user = await get_current_user(request, session_token)
    
    # Build query based on user type
    query = {}
    
    # If user is investor, show only startup posts
    if user.profile_type == "investor":
        startup_users = await db.users.find({"profile_type": "startup"}, {"user_id": 1, "_id": 0}).to_list(None)
        startup_user_ids = [u["user_id"] for u in startup_users]
        query["user_id"] = {"$in": startup_user_ids}
    
    # If user is startup, show all posts
    
    # Apply filters
    if industry:
        query["industry"] = industry
    
    posts = await db.posts.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return [Post(**post) for post in posts]

@api_router.post("/posts/{post_id}/like")
async def like_post(
    post_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Like/unlike a post"""
    user = await get_current_user(request, session_token)
    
    post = await db.posts.find_one({"post_id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    likes = post.get("likes", [])
    
    if user.user_id in likes:
        # Unlike
        await db.posts.update_one(
            {"post_id": post_id},
            {"$pull": {"likes": user.user_id}}
        )
        return {"liked": False}
    else:
        # Like
        await db.posts.update_one(
            {"post_id": post_id},
            {"$addToSet": {"likes": user.user_id}}
        )
        
        # Create notification
        if post["user_id"] != user.user_id:
            notif = Notification(
                user_id=post["user_id"],
                type="like",
                content=f"{user.name} liked your post",
                related_user_id=user.user_id,
                related_post_id=post_id
            )
            await db.notifications.insert_one(notif.dict())
        
        return {"liked": True}

@api_router.get("/posts/{post_id}/comments", response_model=List[Comment])
async def get_comments(
    post_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Get comments for a post"""
    await get_current_user(request, session_token)
    
    comments = await db.comments.find({"post_id": post_id}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [Comment(**comment) for comment in comments]

@api_router.post("/posts/{post_id}/comments", response_model=Comment)
async def create_comment(
    post_id: str,
    comment_data: CommentCreate,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Add comment to post"""
    user = await get_current_user(request, session_token)
    
    post = await db.posts.find_one({"post_id": post_id}, {"_id": 0})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    
    comment = Comment(
        post_id=post_id,
        user_id=user.user_id,
        content=comment_data.content
    )
    
    await db.comments.insert_one(comment.dict())
    
    # Increment comment count
    await db.posts.update_one(
        {"post_id": post_id},
        {"$inc": {"comments_count": 1}}
    )
    
    # Create notification
    if post["user_id"] != user.user_id:
        notif = Notification(
            user_id=post["user_id"],
            type="comment",
            content=f"{user.name} commented on your post",
            related_user_id=user.user_id,
            related_post_id=post_id
        )
        await db.notifications.insert_one(notif.dict())
    
    return comment

# ============= CONNECTION ROUTES =============

@api_router.post("/connections/request/{receiver_id}")
async def send_connection_request(
    receiver_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Send connection request"""
    user = await get_current_user(request, session_token)
    
    if user.user_id == receiver_id:
        raise HTTPException(status_code=400, detail="Cannot connect with yourself")
    
    # Check if connection already exists
    existing = await db.connections.find_one({
        "$or": [
            {"requester_id": user.user_id, "receiver_id": receiver_id},
            {"requester_id": receiver_id, "receiver_id": user.user_id}
        ]
    })
    
    if existing:
        raise HTTPException(status_code=400, detail="Connection already exists")
    
    connection = Connection(
        requester_id=user.user_id,
        receiver_id=receiver_id
    )
    
    await db.connections.insert_one(connection.dict())
    
    # Create notification
    notif = Notification(
        user_id=receiver_id,
        type="connection_request",
        content=f"{user.name} sent you a connection request",
        related_user_id=user.user_id
    )
    await db.notifications.insert_one(notif.dict())
    
    return connection

@api_router.post("/connections/{connection_id}/accept")
async def accept_connection(
    connection_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Accept connection request"""
    user = await get_current_user(request, session_token)
    
    connection = await db.connections.find_one({"connection_id": connection_id}, {"_id": 0})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    if connection["receiver_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.connections.update_one(
        {"connection_id": connection_id},
        {"$set": {"status": "accepted", "updated_at": datetime.now(timezone.utc)}}
    )
    
    # Create notification
    notif = Notification(
        user_id=connection["requester_id"],
        type="connection_accepted",
        content=f"{user.name} accepted your connection request",
        related_user_id=user.user_id
    )
    await db.notifications.insert_one(notif.dict())
    
    return {"message": "Connection accepted"}

@api_router.post("/connections/{connection_id}/reject")
async def reject_connection(
    connection_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Reject connection request"""
    user = await get_current_user(request, session_token)
    
    connection = await db.connections.find_one({"connection_id": connection_id}, {"_id": 0})
    if not connection:
        raise HTTPException(status_code=404, detail="Connection not found")
    
    if connection["receiver_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.connections.update_one(
        {"connection_id": connection_id},
        {"$set": {"status": "rejected", "updated_at": datetime.now(timezone.utc)}}
    )
    
    return {"message": "Connection rejected"}

@api_router.get("/connections", response_model=List[Connection])
async def get_connections(
    request: Request,
    session_token: Optional[str] = Cookie(None),
    status: Optional[str] = None
):
    """Get user's connections"""
    user = await get_current_user(request, session_token)
    
    query = {
        "$or": [
            {"requester_id": user.user_id},
            {"receiver_id": user.user_id}
        ]
    }
    
    if status:
        query["status"] = status
    
    connections = await db.connections.find(query, {"_id": 0}).to_list(None)
    return [Connection(**conn) for conn in connections]

# ============= MESSAGE ROUTES =============

@api_router.post("/messages", response_model=Message)
async def send_message(
    message_data: MessageCreate,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Send a message"""
    user = await get_current_user(request, session_token)
    
    # Check if users are connected
    connection = await db.connections.find_one({
        "$or": [
            {"requester_id": user.user_id, "receiver_id": message_data.receiver_id, "status": "accepted"},
            {"requester_id": message_data.receiver_id, "receiver_id": user.user_id, "status": "accepted"}
        ]
    })
    
    if not connection:
        raise HTTPException(status_code=403, detail="Not connected with this user")
    
    message = Message(
        sender_id=user.user_id,
        receiver_id=message_data.receiver_id,
        content=message_data.content
    )
    
    await db.messages.insert_one(message.dict())
    
    # Create notification
    notif = Notification(
        user_id=message_data.receiver_id,
        type="message",
        content=f"New message from {user.name}",
        related_user_id=user.user_id
    )
    await db.notifications.insert_one(notif.dict())
    
    # Emit socket event
    await sio.emit('new_message', message.dict(), room=message_data.receiver_id)
    
    return message

@api_router.get("/messages/{other_user_id}", response_model=List[Message])
async def get_messages(
    other_user_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None),
    skip: int = 0,
    limit: int = 50
):
    """Get messages with a user"""
    user = await get_current_user(request, session_token)
    
    messages = await db.messages.find({
        "$or": [
            {"sender_id": user.user_id, "receiver_id": other_user_id},
            {"sender_id": other_user_id, "receiver_id": user.user_id}
        ]
    }, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Mark messages as read
    await db.messages.update_many(
        {"sender_id": other_user_id, "receiver_id": user.user_id, "read": False},
        {"$set": {"read": True}}
    )
    
    return [Message(**msg) for msg in reversed(messages)]

@api_router.get("/conversations")
async def get_conversations(
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Get list of conversations"""
    user = await get_current_user(request, session_token)
    
    # Get all messages where user is sender or receiver
    pipeline = [
        {
            "$match": {
                "$or": [
                    {"sender_id": user.user_id},
                    {"receiver_id": user.user_id}
                ]
            }
        },
        {
            "$sort": {"created_at": -1}
        },
        {
            "$group": {
                "_id": {
                    "$cond": [
                        {"$eq": ["$sender_id", user.user_id]},
                        "$receiver_id",
                        "$sender_id"
                    ]
                },
                "last_message": {"$first": "$$ROOT"}
            }
        },
        {
            "$project": {
                "_id": 1,
                "last_message.message_id": 1,
                "last_message.sender_id": 1,
                "last_message.receiver_id": 1,
                "last_message.content": 1,
                "last_message.read": 1,
                "last_message.created_at": 1
            }
        }
    ]
    
    conversations = await db.messages.aggregate(pipeline).to_list(None)
    
    result = []
    for conv in conversations:
        other_user_id = conv["_id"]
        last_msg = conv["last_message"]
        
        # Remove MongoDB _id from last_message
        if "_id" in last_msg:
            del last_msg["_id"]
        
        # Get other user info
        other_user = await db.users.find_one({"user_id": other_user_id}, {"_id": 0, "name": 1, "picture": 1, "user_id": 1})
        
        # Count unread messages
        unread_count = await db.messages.count_documents({
            "sender_id": other_user_id,
            "receiver_id": user.user_id,
            "read": False
        })
        
        result.append({
            "user": other_user,
            "last_message": last_msg,
            "unread_count": unread_count
        })
    
    return result

# ============= NOTIFICATION ROUTES =============

@api_router.get("/notifications", response_model=List[Notification])
async def get_notifications(
    request: Request,
    session_token: Optional[str] = Cookie(None),
    skip: int = 0,
    limit: int = 20
):
    """Get user notifications"""
    user = await get_current_user(request, session_token)
    
    notifications = await db.notifications.find(
        {"user_id": user.user_id},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return [Notification(**notif) for notif in notifications]

@api_router.post("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    request: Request,
    session_token: Optional[str] = Cookie(None)
):
    """Mark notification as read"""
    user = await get_current_user(request, session_token)
    
    await db.notifications.update_one(
        {"notification_id": notification_id, "user_id": user.user_id},
        {"$set": {"read": True}}
    )
    
    return {"message": "Marked as read"}

# ============= SEARCH ROUTES =============

@api_router.get("/search/users")
async def search_users(
    request: Request,
    session_token: Optional[str] = Cookie(None),
    query: str = "",
    profile_type: Optional[str] = None,
    industry: Optional[str] = None,
    skip: int = 0,
    limit: int = 20
):
    """Search users"""
    user = await get_current_user(request, session_token)
    
    search_query = {}
    
    if query:
        search_query["$or"] = [
            {"name": {"$regex": query, "$options": "i"}},
            {"startup_name": {"$regex": query, "$options": "i"}},
            {"firm_name": {"$regex": query, "$options": "i"}}
        ]
    
    if profile_type:
        search_query["profile_type"] = profile_type
    
    if industry:
        search_query["$or"] = [
            {"industry": industry},
            {"industry_focus": {"$in": [industry]}}
        ]
    
    users = await db.users.find(search_query, {"_id": 0}).skip(skip).limit(limit).to_list(limit)
    return [User(**u) for u in users]

# ============= SOCKET.IO EVENTS =============

@sio.event
async def connect(sid, environ):
    logger.info(f"Client connected: {sid}")

@sio.event
async def disconnect(sid):
    logger.info(f"Client disconnected: {sid}")

@sio.event
async def join_room(sid, data):
    """Join a room for receiving messages"""
    user_id = data.get("user_id")
    if user_id:
        sio.enter_room(sid, user_id)
        logger.info(f"User {user_id} joined room")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount Socket.IO on a subpath instead of wrapping the entire app
socket_app = socketio.ASGIApp(sio)
app.mount("/ws", socket_app)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
