from db import get_mysql_conn

DDL = [
    """
    CREATE TABLE IF NOT EXISTS users (
        user_id VARCHAR(32) PRIMARY KEY,
        username VARCHAR(64) NOT NULL UNIQUE,
        role ENUM('student','stall','courier','admin') NOT NULL,
        password_hash VARCHAR(255) NOT NULL,
        display_name VARCHAR(64) NOT NULL,
        building_id VARCHAR(16) NULL,
        stall_id VARCHAR(16) NULL,
        status ENUM('active','disabled') NOT NULL DEFAULT 'active',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS stalls (
        stall_id VARCHAR(16) PRIMARY KEY,
        name VARCHAR(64) NOT NULL,
        service_area VARCHAR(16) NOT NULL,
        status ENUM('open','closed') NOT NULL DEFAULT 'open'
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS buildings (
        building_id VARCHAR(16) PRIMARY KEY,
        service_area VARCHAR(16) NOT NULL,
        name VARCHAR(64) NOT NULL
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS courier_buildings (
        courier_id VARCHAR(32) NOT NULL,
        building_id VARCHAR(16) NOT NULL,
        PRIMARY KEY (courier_id, building_id),
        FOREIGN KEY (courier_id) REFERENCES users(user_id),
        FOREIGN KEY (building_id) REFERENCES buildings(building_id)
    ) ENGINE=InnoDB
    """,
    """
    CREATE TABLE IF NOT EXISTS audit_logs (
        log_id BIGINT AUTO_INCREMENT PRIMARY KEY,
        actor_id VARCHAR(32) NOT NULL,
        action VARCHAR(64) NOT NULL,
        target_type VARCHAR(32) NOT NULL,
        target_id VARCHAR(64) NOT NULL,
        detail JSON NULL,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        INDEX idx_actor_time (actor_id, created_at),
        INDEX idx_target (target_type, target_id)
    ) ENGINE=InnoDB
    """,
]

def init_tables():
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            for sql in DDL:
                cur.execute(sql)
        conn.commit()
    finally:
        conn.close()

def seed_base_data():
    conn = get_mysql_conn()
    try:
        with conn.cursor() as cur:
            for bid, area, name in [
                ("A1", "A区", "A1栋"),
                ("A2", "A区", "A2栋"),
                ("B1", "B区", "B1栋"),
                ("B2", "B区", "B2栋"),
                ("C1", "C区", "C1栋"),
            ]:
                cur.execute(
                    "INSERT IGNORE INTO buildings(building_id, service_area, name) VALUES(%s,%s,%s)",
                    (bid, area, name),
                )

            for i in range(1, 21):
                sid = f"S{i:02d}"
                cur.execute(
                    "INSERT IGNORE INTO stalls(stall_id, name, service_area) VALUES(%s,%s,%s)",
                    (sid, f"档口{i}", "A区" if i <= 7 else ("B区" if i <= 14 else "C区")),
                )

            users = [
                ("U01", "stu01", "student", "学生甲", None, None),
                ("U02", "stu02", "student", "学生乙", None, None),
                ("U03", "stu03", "student", "学生丙", None, None),
                ("A01", "stall01", "stall", "档口管理员1", None, "S01"),
                ("C01", "courier01", "courier", "配送员1", "A1", None),
                ("C02", "courier02", "courier", "配送员2", "A1", None),
            ]
            for uid, uname, role, dname, bid, sid in users:
                cur.execute(
                    """
                    INSERT IGNORE INTO users
                    (user_id, username, role, password_hash, display_name, building_id, stall_id)
                    VALUES(%s,%s,%s,%s,%s,%s,%s)
                    """,
                    (uid, uname, role, "demo_hash_not_real", dname, bid, sid),
                )

            for cid, bid in [("C01", "A1"), ("C02", "A1"), ("C02", "A2")]:
                cur.execute(
                    "INSERT IGNORE INTO courier_buildings(courier_id, building_id) VALUES(%s,%s)",
                    (cid, bid),
                )
        conn.commit()
    finally:
        conn.close()

if __name__ == "__main__":
    init_tables()
    seed_base_data()
    print("mysql schema + seed done")
