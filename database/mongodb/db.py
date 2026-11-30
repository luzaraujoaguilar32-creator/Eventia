import os
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "eventia_management")

client = MongoClient(MONGODB_URL)
mongo_db = client[MONGODB_DATABASE]

events_col = mongo_db["events"]
reservations_col = mongo_db["reservations"]
packages_col = mongo_db["packages"]
services_col = mongo_db["services"]
quotations_col = mongo_db["quotations"]
chat_history_col = mongo_db["chat_history"]

def init_mongo():
    client.admin.command("ping")
    reservations_col.create_index([("user_id", ASCENDING), ("event_date", ASCENDING)])
    events_col.create_index([("event_date", ASCENDING), ("space_id", ASCENDING)])
    packages_col.create_index([("name", ASCENDING)], unique=True)
    chat_history_col.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    return True