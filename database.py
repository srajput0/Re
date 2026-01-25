from pymongo import MongoClient
from datetime import datetime

# 🛠️ SETUP: MongoDB Connection
# ⚠️ WARNING: Ye aapka personal password hai. Code share karte waqt ise chupa lein.
MONGO_URI = "mongodb+srv://tigerbundle282:tTaRXh353IOL9mj2@testcookies.2elxf.mongodb.net/?retryWrites=true&w=majority&appName=Testcookies" 
DB_NAME = "JoinRequestBot"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

groups_col = db["groups"]
users_col = db["users"]

# --- ✅ EXISTING FUNCTIONS (Purane wale) ---

def add_user(user):
    """User ko database me save ya update karta hai"""
    users_col.update_one(
        {"user_id": user.id},
        {"$set": {"first_name": user.first_name, "username": user.username, "last_seen": datetime.now()}},
        upsert=True
    )

def log_approval(chat_id):
    """Approved request count badhata hai"""
    groups_col.update_one({"chat_id": chat_id}, {"$inc": {"approved_count": 1}}, upsert=True)

def log_request_event(chat_id):
    """Total requests count badhata hai"""
    groups_col.update_one({"chat_id": chat_id}, {"$inc": {"total_requests": 1}}, upsert=True)

def get_group_stats(chat_id):
    """Group ka stats nikalta hai"""
    return groups_col.find_one({"chat_id": chat_id})

# --- 🔥 NEW FUNCTIONS FOR BROADCAST (Naye wale) ---

def get_all_users():
    """Sare users ki list nikalega (Broadcast ke liye)"""
    return users_col.find({})

def get_all_groups():
    """Sare groups ki list nikalega"""
    return groups_col.find({})

def delete_user(user_id):
    """Jo user bot block kar dega, use DB se hata dega taaki broadcast fast ho"""
    users_col.delete_one({"user_id": user_id})

def get_total_users_count():
    """Total users kitne hai ye ginti karega"""
    return users_col.count_documents({})
    
