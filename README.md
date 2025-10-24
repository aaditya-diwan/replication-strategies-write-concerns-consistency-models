# Distributed Systems Lab: MongoDB Replication and Consistency

## Overview

This project demonstrates fundamental concepts of distributed systems, specifically focusing on MongoDB's replication mechanisms, write concerns, and consistency models. It utilizes Docker and Docker Compose to set up a multi-node MongoDB replica set and Python scripts to interact with it, illustrating the trade-offs between consistency, availability, and partition tolerance (CAP theorem).

## Technologies Used

*   **Python:** For scripting interactions with MongoDB.
*   **PyMongo:** The official MongoDB driver for Python.
*   **Docker:** Containerization platform.
*   **Docker Compose:** For defining and running multi-container Docker applications.
*   **MongoDB:** The NoSQL database used for demonstration.

## File Breakdown

### `docker-compose.yml`

This file defines the Docker services required to set up a 3-node MongoDB replica set and run the Python demonstration scripts.

*   **`mongo1`, `mongo2`, `mongo3`**: These services each run a MongoDB instance configured to be part of the `rs0` replica set. They expose different ports (27017, 27018, 27019 respectively) for external access and use named volumes for persistent data storage. Health checks are included to ensure the MongoDB instances are ready.
*   **`mongo-setup`**: This service initializes the `rs0` replica set by connecting to `mongo1` and adding `mongo1`, `mongo2`, and `mongo3` as members. It depends on all MongoDB nodes being healthy.
*   **`consistency-model`**: This service runs the `consistency_model.py` script. It's a Python container that installs dependencies from `requirements.txt` and then executes the consistency experiments.
*   *(Commented out services: `setup-db`, `replication-strategies`)*: These are commented out but show how `setup_database.py` and `replication_strategies.py` could be run as separate Docker services. In the current setup, `consistency-model` is the primary script executed by Docker Compose.

### `requirements.txt`

This file lists the Python dependencies required for the project:

*   `pymongo==4.6.1`: The Python driver for MongoDB, enabling interaction with the database.
*   `python-dotenv==1.0.0`: (Though not explicitly used in the provided scripts, it's a common dependency for managing environment variables).

### `setup_database.py`

This Python script is responsible for initializing the MongoDB database and a sample collection.

*   It attempts to connect to the MongoDB replica set, retrying multiple times if the connection isn't immediately available.
*   It connects to a database named `lab_database` and targets a collection named `user_profiles`.
*   It drops the `user_profiles` collection (if it exists) to ensure a clean state for each run.
*   It inserts three sample user profiles into the `user_profiles` collection.

### `replication_strategies.py`

This script demonstrates different aspects of MongoDB replication, focusing on write concerns and failover.

*   **`write_concern_experiment()`**:
    *   Explores the impact of various `write_concern` settings (`w=1`, `w=2`, `w=3`, `w="majority"`) on write latency and data durability.
    *   `w=1`: Primary only acknowledgment (fastest, least durable).
    *   `w=2`: Primary + 1 secondary acknowledgment.
    *   `w=3`: All nodes acknowledgment (slowest, most durable).
    *   `w="majority"`: Majority of nodes acknowledgment (balanced durability and performance).
*   **`leader_follower_model()` (Primary-Backup Experiment)**:
    *   Connects to the replica set and displays its current status (PRIMARY, SECONDARY).
    *   Performs a write operation to the primary node.
    *   Verifies that the data has replicated to secondary nodes.
    *   Simulates a primary failure by forcing the primary to "step down" using `replSetStepDown`.
    *   Observes the replica set's automatic failover process, where a new primary is elected.
    *   Attempts a write during the failover to show how the system handles writes with a new primary.
    *   Monitors the replica set status after the step-down and subsequent rejoining of the original primary as a secondary.

### `consistency_model.py`

This script illustrates two common consistency models in distributed databases: Strong Consistency and Eventual Consistency.

*   **`strong_consistency_model()`**:
    *   Configures a collection with `write_concern=WriteConcern(w="majority")` and `read_concern=ReadConcern("majority")` to enforce strong consistency.
    *   **Test 1 (Normal Write & Immediate Read):** Demonstrates that data written is immediately visible upon read, even from the same connection.
    *   **Test 2 (Write and Read from Different Connections):** Shows that data written with strong consistency is immediately visible across different nodes (primary and secondary) once the write is acknowledged.
    *   **Test 3 (Behavior During Network Partition):** Explains that strong consistency prioritizes consistency and partition tolerance, potentially sacrificing availability (writes may block or fail if a majority of nodes are unreachable).
    *   Provides an analysis of strong consistency's guarantees, use cases (e.g., financial systems), and trade-offs (lower availability, higher latency).
*   **`eventual_consistency_model()`**:
    *   Configures a collection with `write_concern=WriteConcern(w=1)` and `read_concern=ReadConcern("local")` with `read_preference=ReadPreference.SECONDARY_PREFERRED` to simulate eventual consistency.
    *   **Test 1 (Stale Data Reads):** Demonstrates that immediately after a write to the primary, a read from a secondary might return stale data because replication takes time.
    *   **Test 2 (Monitoring Eventual Propagation):** Shows how updates eventually propagate to secondary nodes over a short period.
    *   **Test 3 (Eventual Consistency Loop):** Implements a polling mechanism to wait until a secondary node eventually reflects the latest write, highlighting the "eventual" nature.
    *   Provides an analysis of eventual consistency's advantages (higher availability, lower latency, better performance) and disadvantages (stale reads).
    *   Lists common use cases (e.g., social media, user preferences, analytics) where eventual consistency is acceptable.

## How to Run

1.  **Ensure Docker is running:** Make sure Docker Desktop or your Docker daemon is active.
2.  **Navigate to the project directory:** Open your terminal or command prompt and go to the `distributed-systems-lab` directory.
3.  **Start the services:**
    ```bash
    docker-compose up --build
    ```
    This command will:
    *   Build the Python service images (if not already built).
    *   Start the three MongoDB instances (`mongo1`, `mongo2`, `mongo3`).
    *   Wait for the MongoDB instances to become healthy.
    *   Initialize the replica set (`mongo-setup`).
    *   Run the `consistency_model.py` script within the `consistency-model` container, which will execute the consistency experiments.
4.  **Observe the output:** The terminal will display the output from the `consistency_model.py` script, showing the results of the strong and eventual consistency experiments.
5.  **Stop the services:** To stop and remove the Docker containers, networks, and volumes:
    ```bash
    docker-compose down -v
    ```
    The `-v` flag removes the named volumes, ensuring a clean slate for the next run.

To run `setup_database.py` or `replication_strategies.py` you would uncomment their respective services in `docker-compose.yml` and run `docker-compose up --build` again, or execute them directly in a Python environment after the MongoDB replica set is up and running.
