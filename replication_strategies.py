from pymongo import MongoClient
from pymongo.write_concern import WriteConcern
from pymongo.read_concern import ReadConcern
from pymongo.read_preferences import ReadPreference
import time
from datetime import datetime
from pymongo.errors import OperationFailure
import subprocess

client = MongoClient("mongodb://mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0")

db = client["lab_database"]
collection = db["user_profiles"]

def write_concern_experiment():
    write_concerns = [
    
    ("w=2 (PRIMARY + 1 SECONDARY)", {"w": 2}),
    ("w=3 (ALL nodes)", {"w": 3}),
    ("majority", {"w": "majority"}),
    ("w=1 (PRIMARY only)", {"w": 1}),
    ]

    print("=" * 70)
    print("WRITE CONCERN EXPERIMENT")
    print("=" * 70)

    for i, (concern_name, concern_config) in enumerate(write_concerns, start=1):
        coll_with_concern = collection.with_options(
            write_concern= WriteConcern(**concern_config)
        )
        
        test_user = {
            "user_id": 100 + i,
            "username": f"user_concern_{concern_name}",
            "email": f"user_{concern_name}@gmail.com",
            "last_login_time": datetime.now(),
            "status": "test"
        }
        
        start_time = time.time()
        result = coll_with_concern.insert_one(test_user)
        latency = (time.time() - start_time) * 1000  # Convert to milliseconds
        
        print(f"\n{concern_name}")
        print(f"  Latency: {latency:.2f}ms")
        print(f"  Data durability: ", end="")
        
        if concern_config.get("w") == 1:
            print("Written to PRIMARY only (fast, less durable)")
        elif concern_config.get("w") == 2:
            print("Written to PRIMARY and 1 SECONDARY (balanced)")
        elif concern_config.get("w") == 3:
            print("Written to all nodes (slowest, most durable)")
        elif concern_config.get("w") == "majority":
            print("Written to majority of nodes (very durable)")

        print("\n" + "=" * 70)
        print("OBSERVATIONS:")
        print("- w=1 has lowest latency but if PRIMARY fails before replication, data is lost")
        print("- w=majority provides good balance between performance and durability")
        print("- w=all (w=3) is slowest but ensures data exists everywhere")
        print("=" * 70)


def leader_follower_model():
    print("=" * 70)
    print("PRIMARY-BACKUP (LEADER-FOLLOWER) EXPERIMENT")
    print("=" * 70)

    # Connect to MongoDB replica set
    client = MongoClient("mongodb://mongo1:27017,mongo2:27018,mongo3:27019/?replicaSet=rs0")
    db = client["lab_database"]
    collection = db["user_profiles"]

    # Step 1: Check current replica set status
    print("\n[STEP 1] Current Replica Set Status:")
    admin_db = client["admin"]

    try:
        status = admin_db.command("replSetGetStatus")
    except Exception as e:
        print(f"  ✗ Unable to fetch replica set status: {e}")
        return

    for member in status["members"]:
        state_map = {1: "PRIMARY", 2: "SECONDARY", 7: "ARBITER"}
        state = state_map.get(member["state"], "UNKNOWN")
        print(f"  {member['name']}: {state}")

    # Step 2: Write to primary
    print("\n[STEP 2] Writing data to PRIMARY:")
    primary_write = {
        "user_id": 999,
        "username": "primary_test",
        "email": "primary@test.com",
        "status": "written_to_primary"
    }

    try:
        result = collection.insert_one(primary_write)
        print(f"  ✓ Document inserted: {result.inserted_id}")
    except Exception as e:
        print(f"  ✗ Failed to insert document: {e}")
        return

    # Step 3: Check replication to secondaries
    print("\n[STEP 3] Checking if data replicated to SECONDARY nodes:")
    time.sleep(2)  # Give replication time
    try:
        secondary_client = MongoClient(
            "mongodb://mongo2:27018/?replicaSet=rs0",
            read_preference=ReadPreference.SECONDARY
        )
        secondary_db = secondary_client["lab_database"]
        secondary_collection = secondary_db["user_profiles"]

        doc = secondary_collection.find_one({"user_id": 999})
        if doc:
            print(f"  ✓ Data found on SECONDARY: {doc['username']}")
        else:
            print("  ✗ Data NOT yet replicated to SECONDARY")
        secondary_client.close()
    except Exception as e:
        print(f"  ✗ Cannot connect/read from secondary: {e}")

    # Step 4: Simulate primary failure via replSetStepDown
    print("\n[STEP 4] Simulating PRIMARY failure (step down):")
    try:
        # Connect directly to the current primary
        primary_client = MongoClient("mongodb://mongo1:27017/?replicaSet=rs0")
        admin = primary_client["admin"]
        print("  Forcing primary to step down for 60 seconds...")
        admin.command({"replSetStepDown": 60, "force": True})
    except Exception as e:
        print(f"  ✓ Primary stepped down (or connection closed): {e}")

    # Wait for election to complete
    time.sleep(5)

    # Step 5: Attempt to write after failover
    print("\n[STEP 5] Attempting write with new PRIMARY:")
    test_user_during_failover = {
        "user_id": 1000,
        "username": "written_after_failover",
        "email": "failover@test.com",
        "status": "test"
    }

    try:
        result = collection.insert_one(test_user_during_failover)
        print(f"  ✓ Write succeeded! New PRIMARY accepted the write.")
    except OperationFailure as e:
        print(f"  ✗ Write failed: {e}")
        print("  (Replica set may not have elected a new primary yet)")

    # Step 6: Show new replica set status
    print("\n[STEP 6] New Replica Set Status (after stepdown):")
    try:
        new_status = admin_db.command("replSetGetStatus")
        for member in new_status["members"]:
            state_map = {1: "PRIMARY", 2: "SECONDARY", 7: "ARBITER"}
            state = state_map.get(member["state"], "UNKNOWN")
            print(f"  {member['name']}: {state}")
    except Exception as e:
        print(f"  ✗ Cannot fetch status: {e}")

    # Step 7: Wait and restore the original primary
    print("\n[STEP 7] Waiting for the original PRIMARY to rejoin:")
    time.sleep(60)
    try:
        final_status = admin_db.command("replSetGetStatus")
        for member in final_status["members"]:
            state_map = {1: "PRIMARY", 2: "SECONDARY", 7: "ARBITER"}
            state = state_map.get(member["state"], "UNKNOWN")
            print(f"  {member['name']}: {state}")
    except Exception as e:
        print(f"  ✗ Unable to get final status: {e}")

    print("\n" + "=" * 70)
    print("KEY OBSERVATIONS:")
    print("- Primary automatically steps down and triggers an election")
    print("- One of the secondaries becomes the new PRIMARY")
    print("- Writes continue without shutting down any container")
    print("- The stepped-down node rejoins as a SECONDARY after timeout")
    print("=" * 70)

    def leaderless_mode():
        print("MongoDB does not support leaderless mode.")


if __name__ == "__main__":
    write_concern_experiment()
    leader_follower_model()
    client.close()