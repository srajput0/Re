
from pymongo import MongoClient
from datetime import datetime

# 🛠️ SETUP: Apna MongoDB URL yahan dalein
MONGO_URI = "mongodb+srv://tigerbundle282:tTaRXh353IOL9mj2@testcookies.2elxf.mongodb.net/?retryWrites=true&w=majority&appName=Testcookies" 
DB_NAME = "JoinRequestBot"

client = MongoClient(MONGO_URI)
db = client[DB_NAME]

groups_col = db["groups"]
users_col = db["users"]

def add_user(user):
    users_col.update_one(
        {"user_id": user.id},
        {"$set": {"first_name": user.first_name, "username": user.username, "last_seen": datetime.now()}},
        upsert=True
    )

def log_approval(chat_id):
    groups_col.update_one({"chat_id": chat_id}, {"$inc": {"approved_count": 1}})

def log_request_event(chat_id):
    groups_col.update_one({"chat_id": chat_id}, {"$inc": {"total_requests": 1}})

def get_group_stats(chat_id):
    return groups_col.find_one({"chat_id": chat_id})
