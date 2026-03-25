import aiomysql
import logging
from datetime import datetime
from config import DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME

logger = logging.getLogger(__name__)
_pool: aiomysql.Pool | None = None

async def init_db() -> None:
    """Инициализация пула соединений и создание таблиц."""
    global _pool
    _pool = await aiomysql.create_pool(
        host=DB_HOST, port=DB_PORT,
        user=DB_USER, password=DB_PASSWORD,
        db=DB_NAME, charset="utf8mb4",
        autocommit=True, minsize=2, maxsize=10,
    )
    await _create_tables()
    logger.info("База данных MySQL подключена")


async def close_db() -> None:
    if _pool:
        _pool.close()
        await _pool.wait_closed()


async def _get_conn():
    return await _pool.acquire()


async def _release(conn):
    _pool.release(conn)



#  DDL — СОЗДАНИЕ ТАБЛИЦ

async def _create_tables() -> None:
    ddl_statements = [
        """
        CREATE TABLE IF NOT EXISTS users (
            id            BIGINT PRIMARY KEY,
            username      VARCHAR(64),
            full_name     VARCHAR(128)  NOT NULL,
            phone         VARCHAR(32),
            account_num   VARCHAR(20)   UNIQUE,
            address       VARCHAR(255),
            registered_at DATETIME      DEFAULT CURRENT_TIMESTAMP,
            is_blocked    TINYINT(1)    DEFAULT 0
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS meter_readings (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     BIGINT       NOT NULL,
            meter_type  VARCHAR(32)  NOT NULL,
            value       DECIMAL(12,2) NOT NULL,
            submitted_at DATETIME    DEFAULT CURRENT_TIMESTAMP,
            status      ENUM('pending','accepted','rejected') DEFAULT 'pending',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS applications (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     BIGINT       NOT NULL,
            app_type    VARCHAR(64)  NOT NULL,
            description TEXT         NOT NULL,
            phone       VARCHAR(32)  NOT NULL,
            status      ENUM('new','in_progress','completed','cancelled') DEFAULT 'new',
            created_at  DATETIME     DEFAULT CURRENT_TIMESTAMP,
            updated_at  DATETIME     DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS consumption (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     BIGINT         NOT NULL,
            service     VARCHAR(64)    NOT NULL,
            volume      DECIMAL(12,2)  NOT NULL,
            amount      DECIMAL(12,2)  NOT NULL,
            tariff      DECIMAL(10,4)  NOT NULL,
            period      VARCHAR(7)     NOT NULL,
            created_at  DATETIME       DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS feedbacks (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     BIGINT   NOT NULL,
            message     TEXT     NOT NULL,
            rating      TINYINT,
            created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
        """
        CREATE TABLE IF NOT EXISTS notifications (
            id          INT AUTO_INCREMENT PRIMARY KEY,
            user_id     BIGINT       NOT NULL,
            title       VARCHAR(128) NOT NULL,
            body        TEXT         NOT NULL,
            is_read     TINYINT(1)   DEFAULT 0,
            sent_at     DATETIME     DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
        """,
    ]
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            for stmt in ddl_statements:
                await cur.execute(stmt)
    finally:
        await _release(conn)

#  ПОЛЬЗОВАТЕЛИ

async def upsert_user(user_id: int, username: str | None, full_name: str) -> None:
    sql = """
        INSERT INTO users (id, username, full_name)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE username=VALUES(username), full_name=VALUES(full_name)
    """
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(sql, (user_id, username, full_name))
    finally:
        await _release(conn)


async def get_user(user_id: int) -> dict | None:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT * FROM users WHERE id=%s", (user_id,))
            return await cur.fetchone()
    finally:
        await _release(conn)


async def update_user_phone(user_id: int, phone: str) -> None:
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute("UPDATE users SET phone=%s WHERE id=%s", (phone, user_id))
    finally:
        await _release(conn)


async def update_user_account(user_id: int, account: str) -> bool:
    """Привязка лицевого счёта. Возвращает False если номер уже занят."""
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id FROM users WHERE account_num=%s AND id!=%s", (account, user_id)
            )
            if await cur.fetchone():
                return False
            await cur.execute(
                "UPDATE users SET account_num=%s WHERE id=%s", (account, user_id)
            )
            return True
    finally:
        await _release(conn)

#  ПОКАЗАНИЯ СЧЁТЧИКОВ

async def add_meter_reading(user_id: int, meter_type: str, value: float) -> int:
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO meter_readings (user_id, meter_type, value) VALUES (%s,%s,%s)",
                (user_id, meter_type, value)
            )
            return cur.lastrowid
    finally:
        await _release(conn)


async def get_last_readings(user_id: int, limit: int = 5) -> list[dict]:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                """SELECT meter_type, value, submitted_at, status
                   FROM meter_readings WHERE user_id=%s
                   ORDER BY submitted_at DESC LIMIT %s""",
                (user_id, limit)
            )
            return await cur.fetchall()
    finally:
        await _release(conn)


async def get_prev_reading(user_id: int, meter_type: str) -> dict | None:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                """SELECT value, submitted_at FROM meter_readings
                   WHERE user_id=%s AND meter_type=%s AND status='accepted'
                   ORDER BY submitted_at DESC LIMIT 1""",
                (user_id, meter_type)
            )
            return await cur.fetchone()
    finally:
        await _release(conn)

#  ЗАЯВКИ

async def create_application(user_id: int, app_type: str, description: str, phone: str) -> int:
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO applications (user_id, app_type, description, phone) VALUES (%s,%s,%s,%s)",
                (user_id, app_type, description, phone)
            )
            return cur.lastrowid
    finally:
        await _release(conn)


async def get_user_applications(user_id: int, limit: int = 5) -> list[dict]:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                """SELECT id, app_type, status, created_at
                   FROM applications WHERE user_id=%s
                   ORDER BY created_at DESC LIMIT %s""",
                (user_id, limit)
            )
            return await cur.fetchall()
    finally:
        await _release(conn)

#  РАСЧЁТЫ ПОТРЕБЛЕНИЯ

async def save_calculation(user_id: int, service: str, volume: float,
                            amount: float, tariff: float) -> None:
    period = datetime.now().strftime("%Y-%m")
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                """INSERT INTO consumption (user_id, service, volume, amount, tariff, period)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (user_id, service, volume, amount, tariff, period)
            )
    finally:
        await _release(conn)
async def get_consumption_history(user_id: int, limit: int = 6) -> list[dict]:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                """SELECT service, volume, amount, tariff, period
                   FROM consumption WHERE user_id=%s
                   ORDER BY created_at DESC LIMIT %s""",
                (user_id, limit)
            )
            return await cur.fetchall()
    finally:
        await _release(conn)

#  ОБРАТНАЯ СВЯЗЬ

async def save_feedback(user_id: int, message: str, rating: int | None = None) -> int:
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO feedbacks (user_id, message, rating) VALUES (%s,%s,%s)",
                (user_id, message, rating)
            )
            return cur.lastrowid
    finally:
        await _release(conn)

#  УВЕДОМЛЕНИЯ

async def get_unread_notifications(user_id: int) -> list[dict]:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute(
                "SELECT id, title, body, sent_at FROM notifications WHERE user_id=%s AND is_read=0",
                (user_id,)
            )
            rows = await cur.fetchall()
            if rows:
                ids = [r["id"] for r in rows]
                fmt = ",".join(["%s"] * len(ids))
                await cur.execute(f"UPDATE notifications SET is_read=1 WHERE id IN ({fmt})", ids)
            return rows
    finally:
        await _release(conn)
async def send_notification(user_id: int, title: str, body: str) -> None:
    conn = await _get_conn()
    try:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO notifications (user_id, title, body) VALUES (%s,%s,%s)",
                (user_id, title, body)
            )
    finally:
        await _release(conn)

#  СТАТИСТИКА (для администратора)

async def get_stats() -> dict:
    conn = await _get_conn()
    try:
        async with conn.cursor(aiomysql.DictCursor) as cur:
            await cur.execute("SELECT COUNT(*) AS cnt FROM users")
            users = (await cur.fetchone())["cnt"]

            await cur.execute("SELECT COUNT(*) AS cnt FROM meter_readings WHERE DATE(submitted_at)=CURDATE()")
            readings_today = (await cur.fetchone())["cnt"]

            await cur.execute("SELECT COUNT(*) AS cnt FROM applications WHERE status='new'")
            apps_new = (await cur.fetchone())["cnt"]

            await cur.execute("SELECT COUNT(*) AS cnt FROM applications WHERE status='in_progress'")
            apps_in_progress = (await cur.fetchone())["cnt"]

            await cur.execute(
                "SELECT COUNT(*) AS cnt FROM meter_readings WHERE MONTH(submitted_at)=MONTH(CURDATE())"
            )
            readings_month = (await cur.fetchone())["cnt"]

            return {
                "users": users,
                "readings_today": readings_today,
                "readings_month": readings_month,
                "apps_new": apps_new,
                "apps_in_progress": apps_in_progress,
            }
    finally:
        await _release(conn)
