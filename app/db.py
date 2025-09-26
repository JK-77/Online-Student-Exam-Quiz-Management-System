import os
from typing import Optional
from pymongo import MongoClient
from redis import Redis
from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
from neo4j import GraphDatabase


mongo_client: Optional[MongoClient] = None
redis_client: Optional[Redis] = None
cassandra_cluster: Optional[Cluster] = None
neo4j_driver = None


def init_mongo() -> MongoClient:
    global mongo_client
    if mongo_client is None:
        mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/quiz_db")
        mongo_client = MongoClient(mongo_uri)
    return mongo_client


def get_mongo_db():
    client = init_mongo()
    db = client.get_default_database()
    if db is None:
        db = client.get_database("quiz_db")
    return db


def init_redis() -> Redis:
    global redis_client
    if redis_client is None:
        redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
        redis_client = Redis.from_url(redis_url, decode_responses=True)
    return redis_client


def init_cassandra() -> Cluster:
    global cassandra_cluster
    if cassandra_cluster is None:
        contact_points = os.getenv("CASSANDRA_CONTACT_POINTS", "127.0.0.1").split(",")
        port = int(os.getenv("CASSANDRA_PORT", "9042"))
        cassandra_cluster = Cluster(contact_points, port=port)
    return cassandra_cluster


def get_cassandra_session():
    cluster = init_cassandra()
    keyspace = os.getenv("CASSANDRA_KEYSPACE", "quiz_results")
    session = cluster.connect()
    session.execute(
        f"""
        CREATE KEYSPACE IF NOT EXISTS {keyspace}
        WITH replication = {{ 'class': 'SimpleStrategy', 'replication_factor': '1' }}
        """
    )
    session.set_keyspace(keyspace)
    session.execute(
        """
        CREATE TABLE IF NOT EXISTS results (
            student_id text,
            exam_id text,
            subject text,
            score int,
            total int,
            taken_at timestamp,
            PRIMARY KEY ((student_id), taken_at)
        ) WITH CLUSTERING ORDER BY (taken_at DESC)
        """
    )
    return session


def init_neo4j():
    global neo4j_driver
    if neo4j_driver is None:
        uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
        user = os.getenv("NEO4J_USER", "neo4j")
        password = os.getenv("NEO4J_PASSWORD", "password")
        neo4j_driver = GraphDatabase.driver(uri, auth=(user, password))
    return neo4j_driver


def neo4j_run(query: str, **params):
    driver = init_neo4j()
    with driver.session() as session:
        return session.run(query, **params)


def neo4j_query_single(query: str, **params):
    driver = init_neo4j()
    with driver.session() as session:
        rec = session.run(query, **params).single()
        return dict(rec) if rec else {}


def neo4j_query_all(query: str, **params):
    driver = init_neo4j()
    with driver.session() as session:
        result = session.run(query, **params)
        return [dict(record) for record in result]
