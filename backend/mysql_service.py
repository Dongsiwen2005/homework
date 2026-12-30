import json
from datetime import datetime
from db import get_mysql_conn

def get_user(user_id: str):
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT * FROM users WHERE user_id=%s", (user_id,))
            return cur.fetchone()
    finally:
        conn.close()

def get_courier_buildings(courier_id: str):
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT building_id FROM courier_buildings WHERE courier_id=%s",
                (courier_id,),
            )
            return [row["building_id"] for row in cur.fetchall()]
    finally:
        conn.close()

def courier_covers_building(courier_id: str, building_id: str) -> bool:
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT 1 FROM courier_buildings WHERE courier_id=%s AND building_id=%s",
                (courier_id, building_id),
            )
            return cur.fetchone() is not None
    finally:
        conn.close()

def write_audit(actor_id: str, action: str, target_type: str, target_id: str, detail: dict | None = None):
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO audit_logs(actor_id, action, target_type, target_id, detail, created_at)
                VALUES(%s,%s,%s,%s,%s,%s)
                """,
                (
                    actor_id,
                    action,
                    target_type,
                    target_id,
                    json.dumps(detail or {}, ensure_ascii=False),
                    datetime.utcnow(),
                ),
            )
        conn.commit()
    finally:
        conn.close()
