from datetime import datetime
from pymongo import MongoClient
import time

retries = 12
connected = False

# This only runs when the container is started directly, cannot be run locally
while retries > 0 and not connected:
    try:
        client = MongoClient("mongodb://mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0")
        client.admin.command('ping')
        connected = True
        print("✅ Connected to MongoDB replica set")
    except Exception as e:
        print("Waiting for MongoDB replica set...", e)
        retries -= 1
        time.sleep(5)

if not connected:
    print("❌ Could not connect after multiple retries")
    exit(1)

db = client["lab_database"]
collection = db["user_profiles"]

collection.drop()

sample_users = [
    {
        "user_id": 1,
        "username": "aaditya",
        "email": "aaditya@gmail.com",
        "last_login_time": datetime.now(),
        "status": "active"
    },
    {
        "user_id": 2,
        "username": "slim",
        "email": "slim@gmail.com",
        "last_login_time": datetime.now(),
        "status": "active"
    },
    {
        "user_id": 3,
        "username": "shady",
        "email": "shady@gmail.com",
        "last_login_time": datetime.now(),
        "status": "inactive"
    }
]

result = collection.insert_many(sample_users)
print(f"Inserted {len(result.inserted_ids)} user profiles")

count = collection.count_documents({})
print(f"Total documents in collection: {count}")
