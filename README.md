# Online Quiz & Result Dashboard

![Made with Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0-000?logo=flask&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-quiz_db-47A248?logo=mongodb&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-6380-DC382D?logo=redis&logoColor=white)
![Cassandra](https://img.shields.io/badge/Cassandra-9043-1287B1?logo=apachecassandra&logoColor=white)
![Neo4j](https://img.shields.io/badge/Neo4j-Graph-4581C3?logo=neo4j&logoColor=white)

> A beginner‑friendly full‑stack project that showcases how four NoSQL databases can work together in a real‑world scenario. Built for college assessment and live demo.


## ✨ What it does
- Students register and login
- Attempt MCQ quizzes (multiple subjects/exams)
- Auto‑save answers while attempting (resume safety)
- Submit and view results on a dashboard
- Relationship graph of Student → Attempted → Exam → Subject in Neo4j


## 🧩 Why four NoSQL databases?
- MongoDB (Document): Questions and Users (flexible schema for exams)
- Redis (In‑memory): Live quiz session cache (fast temp answers + short submit lock)
- Cassandra (Wide‑column): Immutable results history (high write throughput, time‑series)
- Neo4j (Graph): Relationship analytics (who attempted what; subjects and exams)


## 🏗️ High‑level Architecture
![Architecture](https://raw.githubusercontent.com/awesomedata/awesome-public-datasets/master/placeholder.png)

- Frontend: HTML + Bootstrap (clean, responsive)
- Backend: Flask (Python)
- Orchestration: Docker Compose (optional but recommended)


## 🔧 Quick Start

### 1) Clone and set up
```bash
cd "/Users/jayeshkriplani/Desktop/quiz demo"
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

### 2) Start databases with Docker (one command)
```bash
docker compose up -d
```
This brings up:
- MongoDB: localhost:27018 (db: quiz_db)
- Redis: localhost:6380
- Cassandra: localhost:9043 (keyspace: quiz_results)
- Neo4j: http://localhost:7475 (Bolt: neo4j://localhost:7688, user: neo4j, pass: change-me)

### 3) Seed demo data
```bash
source .venv/bin/activate
python scripts/load_sample_data.py
```

### 4) Run the app
```bash
export FLASK_ENV=development \
  SECRET_KEY=dev-secret \
  MONGO_URI=mongodb://localhost:27018/quiz_db \
  REDIS_URL=redis://localhost:6380/0 \
  CASSANDRA_CONTACT_POINTS=127.0.0.1 \
  CASSANDRA_PORT=9043 \
  CASSANDRA_KEYSPACE=quiz_results \
  NEO4J_URI=bolt://localhost:7688 \
  NEO4J_USER=neo4j \
  NEO4J_PASSWORD=change-me \
  PORT=5080
python run.py
```
Open: http://localhost:5080

Login (demo): `student@example.com` / `password123`


## 📚 Database Roles (clear mapping for assessment)
- MongoDB → `users`, `questions`
  - Example question: `{ exam_id, subject, id, text, options[], answer }`
- Redis → `quiz:<userId>:<exam_id>` (Hash), `lock:<userId>:<exam_id>` (String, 10s)
  - Saves in‑progress answers with TTL; prevents rapid duplicate submissions
- Cassandra → `results` table (keyspace `quiz_results`)
  - Schema: `(student_id TEXT, taken_at TIMESTAMP, exam_id TEXT, subject TEXT, score INT, total INT)`
- Neo4j → Graph relationships
  - `(Student)-[:ATTEMPTED {score,total}]->(Exam)-[:BELONGS_TO]->(Subject)`


## 🖥️ View Data in each Database (for screenshots)

### MongoDB (Compass)
- Connect URI: `mongodb://localhost:27018/quiz_db`
- Collections: `users`, `questions`
- Useful filters:
  - Find a user: `{ "email": "student@example.com" }`
  - Questions by exam: `{ "exam_id": "exam_math_basics" }`

### Redis (RedisInsight)
- Connect: Host `127.0.0.1`, Port `6380`
- Filter keys: `quiz:*` and `lock:*`
- Inspect `quiz:<userId>:<exam_id>` → hash fields `Q1`, `Q2`, … and `TTL`

### Cassandra (cqlsh)
```bash
docker exec -it quizdemo-cassandra-1 cqlsh
```
```sql
USE quiz_results;
DESCRIBE TABLES;
SELECT * FROM results LIMIT 20;
-- Filter by Mongo _id (same as Cassandra student_id)
SELECT student_id, exam_id, subject, score, total, taken_at
FROM results
WHERE student_id = '<your_mongo_user_id>'
LIMIT 20;
```

### Neo4j (Browser)
- Open: http://localhost:7475 → Connect to `neo4j://localhost:7688` (neo4j / change-me)
```cypher
MATCH (s:Student)-[r:ATTEMPTED]->(e:Exam)-[:BELONGS_TO]->(sub:Subject)
RETURN s, r, e, sub LIMIT 200;
```


## 🧪 How to Demo (5 minutes)
1. Register/Login
2. Go to Exams → start an exam
3. Select options (Redis shows `quiz:*`), Submit (Cassandra row + Neo4j edge)
4. Dashboard shows result + subject chart
5. Open `/admin/insights` → live snapshots for all 4 DBs


## 🗂️ Project Structure
```
app/
  __init__.py        # Flask app factory
  routes.py          # Routes: auth, exams, quiz, dashboard, insights
  db.py              # DB clients + helpers
  utils.py           # Password hashing utils
  templates/         # Jinja templates (Bootstrap)
  static/            # CSS/JS
scripts/
  load_sample_data.py # Seed users + questions
run.py                # Entrypoint
docker-compose.yml    # Local services (Mongo, Redis, Cassandra, Neo4j)
```


## 📄 Report Guide (map to evaluation points)
- Problem Statement: Online quiz with scalable result tracking
- Architecture: Include the diagram above + components list
- Role of each database: See “Database Roles” section
- Python integration: Show `app/db.py`, `routes.py` snippets
- Output screenshots:
  - MongoDB: `users` and `questions` views
  - RedisInsight: `quiz:*` hash, `lock:*` key, TTL
  - Cassandra: `SELECT * FROM results LIMIT 20;` and filtered by student_id
  - Neo4j: graph visualization for ATTEMPTED relationships
  - App UI: Exams, Quiz, Dashboard (with chart), Insights page
- Conclusion: How NoSQL systems complement each other (document vs memory vs wide‑column vs graph)


## 🗓️ Deadline
- Project submission: **15 Oct 2025** (PDF Report + Working Code)


## 🙌 Credits & Notes
- Built with Flask + Bootstrap
- Icons/Badges via shields.io; placeholder architecture image used for README visualization
- Local-only demo credentials; DO NOT use in production

---
Made with ❤️ for college assessment – show the power of polyglot persistence. 
