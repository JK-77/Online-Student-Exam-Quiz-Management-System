from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from datetime import datetime
from .db import get_mongo_db, init_redis, get_cassandra_session, neo4j_run, neo4j_query_single
from .utils import hash_password, verify_password

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/exams")
def exams():
    db = get_mongo_db()
    pipeline = [
        {"$group": {"_id": {"exam_id": "$exam_id", "subject": "$subject"}, "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "exam_id": "$_id.exam_id", "subject": "$_id.subject", "questions": "$count"}},
        {"$sort": {"subject": 1, "exam_id": 1}},
    ]
    rows = list(db["questions"].aggregate(pipeline))
    return render_template("exams.html", exams=rows)


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        if not name or not email or not password:
            flash("All fields are required.", "warning")
            return redirect(url_for("main.register"))
        db = get_mongo_db()
        users = db["users"]
        if users.find_one({"email": email}):
            flash("Email already registered.", "warning")
            return redirect(url_for("main.register"))
        users.insert_one({
            "name": name,
            "email": email,
            "password": hash_password(password),
            "created_at": datetime.utcnow(),
        })
        flash("Registered successfully. Please login.", "success")
        return redirect(url_for("main.login"))
    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").lower().strip()
        password = request.form.get("password", "")
        db = get_mongo_db()
        user = db["users"].find_one({"email": email})
        if not user or not verify_password(user.get("password", ""), password):
            flash("Invalid credentials.", "danger")
            return redirect(url_for("main.login"))
        session["user_id"] = str(user["_id"])  # simple session
        session["email"] = user["email"]
        session["name"] = user.get("name", "Student")
        flash("Logged in.", "success")
        return redirect(url_for("main.exams"))
    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("Logged out.", "info")
    return redirect(url_for("main.index"))


@bp.route("/quiz/<exam_id>", methods=["GET", "POST"])
@bp.route("/quiz", defaults={"exam_id": "exam_math_basics"}, methods=["GET", "POST"])
def quiz(exam_id: str):
    if "user_id" not in session:
        flash("Please login to attempt the quiz.", "warning")
        return redirect(url_for("main.login"))

    db = get_mongo_db()
    questions = list(db["questions"].find({"exam_id": exam_id}))
    if not questions:
        flash("Exam not found.", "warning")
        return redirect(url_for("main.exams"))

    redis = init_redis()
    cache_key = f"quiz:{session['user_id']}:{exam_id}"

    if request.method == "POST":
        lock_key = f"lock:{session['user_id']}:{exam_id}"
        if not redis.set(lock_key, "1", nx=True, ex=10):
            return redirect(url_for("main.dashboard"))

        submitted = {qid: request.form.get(qid) for qid in [q["id"] for q in questions]}
        redis.hset(cache_key, mapping=submitted)
        redis.expire(cache_key, 3600)

        correct = sum(1 for q in questions if submitted.get(q["id"]) == q.get("answer"))
        total = len(questions)

        cs = get_cassandra_session()
        cs.execute(
            """
            INSERT INTO results (student_id, exam_id, subject, score, total, taken_at)
            VALUES (%s, %s, %s, %s, %s, toTimestamp(now()))
            """,
            (session["user_id"], exam_id, questions[0].get("subject", "General"), int(correct), int(total)),
        )

        neo4j_run(
            """
            MERGE (s:Student {id:$sid, email:$email, name:$name})
            MERGE (e:Exam {id:$eid})
            SET e.name = coalesce(e.name, $ename)
            MERGE (sub:Subject {name:$subject})
            MERGE (e)-[:BELONGS_TO]->(sub)
            MERGE (s)-[:ATTEMPTED {score:$score, total:$total}]->(e)
            """,
            sid=session["user_id"], email=session.get("email"), name=session.get("name"),
            eid=exam_id, ename=exam_id.replace("_", " ").title(), subject=questions[0].get("subject", "General"),
            score=int(correct), total=int(total)
        )

        redis.delete(cache_key)
        redis.delete(lock_key)

        flash(f"Submitted. Score: {correct}/{total}", "success")
        return redirect(url_for("main.dashboard"))

    temp_answers = redis.hgetall(cache_key)
    questions_payload = [{
        "id": q["id"],
        "text": q["text"],
        "options": q["options"],
        "selected": temp_answers.get(q["id"]) if temp_answers else None,
    } for q in questions]

    return render_template("quiz.html", questions=questions_payload)


@bp.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please login to view dashboard.", "warning")
        return redirect(url_for("main.login"))

    cs = get_cassandra_session()
    rows = cs.execute(
        "SELECT exam_id, subject, score, total, taken_at FROM results WHERE student_id=%s", (session["user_id"],)
    )
    results = []
    subject_totals = {}
    for r in rows:
        results.append({
            "exam": r.exam_id,
            "score": int(r.score),
            "total": int(r.total),
            "date": r.taken_at.strftime("%Y-%m-%d %H:%M") if hasattr(r.taken_at, 'strftime') else str(r.taken_at),
        })
        subj = getattr(r, "subject", "General") or "General"
        agg = subject_totals.get(subj, {"score": 0, "total": 0})
        agg["score"] += int(r.score)
        agg["total"] += int(r.total)
        subject_totals[subj] = agg

    chart_labels = list(subject_totals.keys())
    chart_values = [round((v["score"] / v["total"]) * 100, 2) if v["total"] else 0 for v in subject_totals.values()]

    return render_template("dashboard.html", results=results, chart_labels=chart_labels, chart_values=chart_values)


@bp.route("/admin/insights")
def admin_insights():
    if "user_id" not in session:
        flash("Please login to view insights.", "warning")
        return redirect(url_for("main.login"))

    db = get_mongo_db()
    users = list(db["users"].find({}, {"password": 0}).limit(5))
    q_stats = list(db["questions"].aggregate([
        {"$group": {"_id": {"exam_id": "$exam_id", "subject": "$subject"}, "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "exam_id": "$_id.exam_id", "subject": "$_id.subject", "questions": "$count"}},
        {"$sort": {"subject": 1, "exam_id": 1}},
        {"$limit": 10}
    ]))

    r = init_redis()
    redis_quiz_keys = sorted([k for k in r.keys("quiz:*")])[:10]
    redis_lock_keys = sorted([k for k in r.keys("lock:*")])[:10]
    redis_first_hash = None
    if redis_quiz_keys:
        redis_first_hash = {"key": redis_quiz_keys[0], "data": r.hgetall(redis_quiz_keys[0])}

    cs = get_cassandra_session()
    cass_rows = cs.execute("SELECT student_id, exam_id, subject, score, total, taken_at FROM results LIMIT 20")
    results = [{
        "student_id": row.student_id,
        "exam_id": row.exam_id,
        "subject": getattr(row, "subject", ""),
        "score": int(row.score),
        "total": int(row.total),
        "taken_at": row.taken_at.strftime("%Y-%m-%d %H:%M") if hasattr(row.taken_at, 'strftime') else str(row.taken_at),
    } for row in cass_rows]

    neo_summary = neo4j_query_single(
        """
        MATCH (s:Student)
        WITH count(s) AS students
        MATCH (e:Exam)
        WITH students, count(e) AS exams
        MATCH (sub:Subject)
        WITH students, exams, count(sub) AS subjects
        MATCH ()-[r:ATTEMPTED]->()
        RETURN students, exams, subjects, count(r) AS attempts
        """
    )

    return render_template("admin_insights.html",
                           users=users,
                           q_stats=q_stats,
                           redis_quiz_keys=redis_quiz_keys,
                           redis_lock_keys=redis_lock_keys,
                           redis_first_hash=redis_first_hash,
                           cassandra_results=results,
                           neo_summary=neo_summary)
