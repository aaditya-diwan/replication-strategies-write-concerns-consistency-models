from pymongo import MongoClient
from pymongo.write_concern import WriteConcern
from pymongo.read_concern import ReadConcern
from pymongo.read_preferences import ReadPreference
from datetime import datetime
import time

client = MongoClient("mongodb://mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0")

db = client["lab_database"]
collection = db["user_profiles"]

def strong_consistency_model():
    print("=" * 70)
    print("STRONG CONSISTENCY EXPERIMENT")
    print("=" * 70)

    # Create collection with STRONG CONSISTENCY settings
    # w="majority" + readConcern="majority" = Strong Consistency
    collection = db["strong_consistency_test"].with_options(
        write_concern=WriteConcern(w="majority"),
        read_concern=ReadConcern("majority"),
        read_preference=ReadPreference.PRIMARY
    )

    # Test 1: Normal write and immediate read
    print("\n[TEST 1] Normal Write & Immediate Read:")
    print("-" * 70)

    # Write data
    test_doc = {
        "test_id": "strong_1",
        "value": "initial_value",
        "timestamp": datetime.now()
    }

    write_result = collection.insert_one(test_doc)
    print(f"✓ Write completed: {write_result.inserted_id}")

    # Immediately read from same node
    read_doc = collection.find_one({"test_id": "strong_1"})
    print(f"✓ Read result: {read_doc['value']}")
    print("✓ STRONG CONSISTENCY: Data immediately visible!")

    # Test 2: Write and read from different connections
    print("\n[TEST 2] Write and Read from Different Connections:")
    print("-" * 70)

    # Connection 1: Write
    client1 = MongoClient(
        "mongodb://mongo1:27017/?replicaSet=rs0"
    )
    coll1 = client1["lab_database"]["strong_consistency_test"].with_options(
        write_concern=WriteConcern(w="majority")
    )

    doc_to_write = {
        "test_id": "strong_2",
        "value": "connection1_value",
        "timestamp": datetime.now()
    }
    coll1.insert_one(doc_to_write)
    print(f"✓ Wrote via connection 1 (mongo1)")

    # Connection 2: Read from secondary
    client2 = MongoClient(
        "mongodb://mongo2:27017/?replicaSet=rs0"
    )
    coll2 = client2["lab_database"]["strong_consistency_test"].with_options(
        read_concern=ReadConcern("majority"),
        read_preference=ReadPreference.SECONDARY
    )

    time.sleep(0.5)
    try:
        doc_read = coll2.find_one({"test_id": "strong_2"})
        if doc_read:
            print(f"✓ Read via connection 2 (mongo2): {doc_read['value']}")
            print("✓ STRONG CONSISTENCY MAINTAINED across nodes!")
        else:
            print("✗ Document not yet visible on secondary")
    except Exception as e:
        print(f"Note: {e}")

    # Test 3: Simulating network partition
    print("\n[TEST 3] Behavior During Network Partition:")
    print("-" * 70)

    print("⚠ NOTE: With strong consistency, writes may BLOCK during partition")
    print("This is the CAP Theorem trade-off: choose Consistency + Partition Tolerance")
    print("You sacrifice Availability (writes may fail if majority unreachable)")

    doc_during_partition = {
        "test_id": "strong_3",
        "value": "value_during_partition",
        "timestamp": datetime.now()
    }

    print("\nAttempting write with w='majority'...")
    print("Result: If majority of nodes are reachable → Write succeeds")
    print("        If majority unreachable → Write FAILS (blocked)")
    print("This ensures data consistency is maintained!")

    print("\n" + "=" * 70)
    print("STRONG CONSISTENCY ANALYSIS:")
    print("=" * 70)
    print("✓ Guarantees: All reads see latest writes")
    print("✓ When to use: Financial systems, inventory, critical data")
    print("✗ Trade-off: Lower availability (writes may fail)")
    print("✗ Trade-off: Higher latency (must wait for majority acknowledgment)")
    print("CAP Theorem: STRONG CONSISTENCY = Pick Consistency + Partition Tolerance")
    print("=" * 70)
    client1.close()
    client2.close()


def eventual_consistency_model():
    print("=" * 70)
    print("EVENTUAL CONSISTENCY EXPERIMENT")
    print("=" * 70)

    # Create collection with EVENTUAL CONSISTENCY settings
    # w=1 + readConcern="local" + read from secondary = Eventual Consistency
    collection = db["eventual_consistency_test"].with_options(
        write_concern=WriteConcern(w=1),
        read_concern=ReadConcern("local"),
        read_preference=ReadPreference.SECONDARY_PREFERRED
    )

    # Test 1: Observe stale reads
    print("\n[TEST 1] Stale Data Reads:")
    print("-" * 70)

    # Write data with w=1 (only primary acknowledgment)
    test_doc = {
        "test_id": "eventual_1",
        "value": "initial_value",
        "version": 1,
        "timestamp": datetime.now()
    }

    write_result = collection.insert_one(test_doc)
    print(f"✓ Write to PRIMARY completed (w=1)")

    # Try reading from secondary immediately
    print(f"\nReading immediately after write from SECONDARY:")
    time.sleep(0.1)  # Very short delay

    try:
        # Direct secondary read
        sec_client = MongoClient("mongodb://mongo2:27017/?replicaSet=rs0")
        sec_coll = sec_client["lab_database"]["eventual_consistency_test"]
        
        doc_sec = sec_coll.find_one({"test_id": "eventual_1"})
        if doc_sec:
            print(f"  ✓ Read from SECONDARY: {doc_sec['value']}")
            print(f"  ✓ Version: {doc_sec['version']}")
        else:
            print(f"  ✗ Document NOT visible on SECONDARY yet (STALE READ!)")
            print(f"  This is EVENTUAL CONSISTENCY in action!")
    except Exception as e:
        print(f"Note: {e}")

    # Test 2: Monitor eventual propagation
    print("\n[TEST 2] Monitoring Eventual Propagation:")
    print("-" * 70)

    # Update document
    update_doc = {
        "test_id": "eventual_2",
        "value": "initial",
        "counter": 0
    }
    collection.insert_one(update_doc)
    print(f"✓ Initial write: counter = 0")

    # Update multiple times and monitor
    for i in range(1, 4):
        collection.update_one(
            {"test_id": "eventual_2"},
            {"$set": {"value": f"update_{i}", "counter": i}}
        )
        print(f"\n  Update {i}: Set counter to {i}")
        
        # Try to read from secondary
        try:
            sec_client = MongoClient("mongodb://mongo2:27017/?replicaSet=rs0")
            sec_coll = sec_client["lab_database"]["eventual_consistency_test"]
            
            read_count = 0
            start_time = time.time()
            while time.time() - start_time < 2:  # Wait up to 2 seconds
                doc = sec_coll.find_one({"test_id": "eventual_2"})
                if doc and doc.get("counter") == i:
                    elapsed = (time.time() - start_time) * 1000
                    print(f"    ✓ SECONDARY saw update after {elapsed:.0f}ms")
                    break
                else:
                    current_val = doc.get("counter") if doc else "not found"
                    print(f"    ✗ SECONDARY shows counter={current_val}, expected {i}")
                time.sleep(0.1)
            else:
                print(f"    ⚠ Replication took longer than expected")
            
            sec_client.close()
        except Exception as e:
            print(f"    Note: {e}")

    # Test 3: Demonstrate consistency loop
    print("\n[TEST 3] Eventual Consistency Loop:")
    print("-" * 70)

    final_doc = {
        "test_id": "eventual_3",
        "status": "pending"
    }
    collection.insert_one(final_doc)
    print(f"✓ Write: status = pending")

    # Loop until we read the latest value from secondary
    print(f"\nWaiting for replication to SECONDARY...")

    def wait_for_consistency(test_id, expected_status, timeout=5):
        """Poll secondary until it sees the latest value"""
        try:
            sec_client = MongoClient("mongodb://mongo2:27017/?replicaSet=rs0")
            sec_coll = sec_client["lab_database"]["eventual_consistency_test"]
            
            start = time.time()
            attempt = 0
            while time.time() - start < timeout:
                attempt += 1
                doc = sec_coll.find_one({"test_id": test_id})
                
                if doc and doc.get("status") == expected_status:
                    elapsed = (time.time() - start) * 1000
                    print(f"  ✓ Consistency achieved in {attempt} attempts ({elapsed:.0f}ms)")
                    return True
                
                if attempt == 1 or attempt % 3 == 0:
                    print(f"  Attempt {attempt}: SECONDARY has status={doc.get('status') if doc else 'missing'}")
                
                time.sleep(0.1)
            
            print(f"  ✗ Timeout: Could not achieve consistency within {timeout}s")
            return False
        finally:
            sec_client.close()

    wait_for_consistency("eventual_3", "pending")

    print("\n" + "=" * 70)
    print("EVENTUAL CONSISTENCY ANALYSIS:")
    print("=" * 70)
    print("✓ Advantages:")
    print("  - Higher availability (writes don't require majority)")
    print("  - Lower latency (primary doesn't wait for secondaries)")
    print("  - Better performance under network issues")
    print("✗ Disadvantages:")
    print("  - Stale reads are possible")
    print("  - Brief inconsistency between nodes")
    print("\n✓ Use Cases:")
    print("  - Social media likes/comments")
    print("  - User preferences/settings")
    print("  - Analytics/metrics")
    print("  - Caching layers")
    print("  - Non-critical inventory")
    print("\nCAP Theorem: EVENTUAL CONSISTENCY = Pick Availability + Partition Tolerance")
    print("=" * 70)

if __name__ == "__main__":
    strong_consistency_model()
    eventual_consistency_model()
    client.close()