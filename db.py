import os, json
import pymysql
from pymysql.cursors import DictCursor

def connect():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=int(os.getenv("DB_PORT", "3307")),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "english_agent"),
        charset="utf8mb4", cursorclass=DictCursor,
        autocommit=False, connect_timeout=8, read_timeout=15, write_timeout=15
    )

def _decode(row):
    if not row: return None
    row["payload"] = json.loads(row["payload"])
    return row

def get_active(student):
    with connect() as c:
        with c.cursor() as cur:
            cur.execute("SELECT id, student, model, status, updated_at, payload FROM exams WHERE student=%s AND status='active' ORDER BY updated_at DESC LIMIT 1", (student,))
            return _decode(cur.fetchone())

def history(student):
    with connect() as c:
        with c.cursor() as cur:
            cur.execute("SELECT id, student, model, status, updated_at, payload FROM exams WHERE student=%s ORDER BY updated_at DESC LIMIT 30", (student,))
            rows = cur.fetchall()
    return [_decode(r) for r in rows]

def save(exam_id, student, model, state):
    payload = json.dumps(state, ensure_ascii=False)
    status = "finished" if state.get("report") else "active"
    with connect() as c:
        with c.cursor() as cur:
            cur.execute("""INSERT INTO exams (id, student, model, status, payload)
                VALUES (%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE student=VALUES(student), model=VALUES(model),
                status=VALUES(status), payload=VALUES(payload), updated_at=CURRENT_TIMESTAMP""",
                (exam_id, student, model, status, payload))
        c.commit()

def start_or_resume(student, model, initial_state):
    active = get_active(student)
    if active:
        return active["payload"], True
    save(initial_state["id"], student, model, initial_state)
    return initial_state, False
