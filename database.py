import sqlite3
import json
from datetime import datetime

DB_PATH = "history.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Створює таблиці якщо їх ще немає."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS queries (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at  TEXT    NOT NULL,
            product_type    TEXT NOT NULL,
            product_name    TEXT NOT NULL,
            budget          TEXT NOT NULL,
            equipment       TEXT NOT NULL,
            results_json    TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_query(product_type, product_name, budget, equipment, results):
    """Зберігає запит і результати у БД."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO queries
            (created_at, product_type, product_name, budget, equipment, results_json)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        product_type,
        product_name,
        budget,
        json.dumps(equipment, ensure_ascii=False),
        json.dumps(results, ensure_ascii=False),
    ))
    conn.commit()
    last_id = cur.lastrowid
    conn.close()
    return last_id


def get_history(limit=20):
    """Повертає останні запити з БД."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, created_at, product_name, budget
        FROM queries
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def get_query_by_id(query_id):
    """Повертає один запис із результатами за його id."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT * FROM queries WHERE id = ?", (query_id,))
    row = cur.fetchone()
    conn.close()
    if row:
        data = dict(row)
        data["equipment"] = json.loads(data["equipment"])
        data["results_json"] = json.loads(data["results_json"])
        return data
    return None


def delete_query(query_id):
    """Видаляє запис із БД."""
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM queries WHERE id = ?", (query_id,))
    conn.commit()
    conn.close()
