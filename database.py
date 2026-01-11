from pymongo import MongoClient
from datetime import datetime

# 🛠️ SETUP: Apna MongoDB URL yahan dalein
MONGO_URI = "mongodb+srv://tigerbundle282:tTaRXh353IOL9mj2@testcookies.2elxf.mongodb.net/?retryWrites=true&w=majority&appName=Testcookies" 
DB_NAME = "JoinRequestBot"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

# Collections
groups_col = db["groups"]   # Group Settings & Count
users_col = db["users"]     # Total Bot Users

# --- Helper Functions ---

def add_user(user):
    """Save unique user to database"""
    users_col.update_one(
        {"user_id": user.id},
        {"$set": {"first_name": user.first_name, "username": user.username, "last_seen": datetime.now()}},
        upsert=True
    )

def get_global_stats():
    """Get total users and groups count"""
    total_users = users_col.count_documents({})
    total_groups = groups_col.count_documents({"req_active": True})
    return total_users, total_groups

def increment_group_join_count(chat_id):
    """Increase the count of approved members for a group"""
    groups_col.update_one(
        {"chat_id": chat_id},
        {"$inc": {"approved_count": 1}} # Counter +1
    )
