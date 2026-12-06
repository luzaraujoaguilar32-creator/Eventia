import os
import certifi
from dotenv import load_dotenv
from pymongo import MongoClient, ASCENDING, DESCENDING

load_dotenv()

MONGODB_URL = os.getenv("MONGODB_URL")
MONGODB_DATABASE = os.getenv("MONGODB_DATABASE", "eventia_management")

app_env = os.getenv("APP_ENV", "development").lower()
client_kwargs = {
    "serverSelectionTimeoutMS": 20000,
    "connectTimeoutMS": 20000,
}

if MONGODB_URL and ("mongodb+srv://" in MONGODB_URL or "tls=true" in MONGODB_URL.lower()):
    client_kwargs["tls"] = True
    client_kwargs["tlsCAFile"] = certifi.where()
    if app_env != "development":
        client_kwargs["tlsAllowInvalidCertificates"] = True

client = MongoClient(MONGODB_URL, **client_kwargs)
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