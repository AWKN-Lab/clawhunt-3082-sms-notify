"""visit_notify_log 发送记录表与预约表（SQLite 存取，生产用 PostgreSQL 16
迁移见 migrations/0001_visit_notify_log.sql，两处字段一致）。

日志列：booking_id / template / status / provider_msg_id /
error_message / attempt。日志不存手机号与核验码。
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS bookings (
    id TEXT PRIMARY KEY,
    phone TEXT NOT NULL,
    visit_date TEXT NOT NULL,
    time_slot TEXT NOT NULL,
    verify_code TEXT NOT NULL,
    manage_url TEXT NOT NULL,
    status TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS visit_notify_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id TEXT NOT NULL,
    template TEXT NOT NULL,
    status TEXT NOT NULL,
    provider_msg_id TEXT NOT NULL DEFAULT '',
    error_message TEXT NOT NULL DEFAULT '',
    attempt INTEGER NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


class NotifyStore:
    def __init__(self, path: str | Path = ":memory:") -> None:
        self.conn = sqlite3.connect(str(path))
        self.conn.executescript(SCHEMA)

    def add_booking(self, booking: dict) -> None:
        self.conn.execute(
            "INSERT INTO bookings (id, phone, visit_date, time_slot,"
            " verify_code, manage_url, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                booking["id"],
                booking["phone"],
                booking["visit_date"],
                booking["time_slot"],
                booking["verify_code"],
                booking["manage_url"],
                booking["status"],
            ),
        )
        self.conn.commit()

    def set_booking_status(self, booking_id: str, status: str) -> None:
        self.conn.execute(
            "UPDATE bookings SET status = ? WHERE id = ?", (status, booking_id)
        )
        self.conn.commit()

    def get_booking(self, booking_id: str) -> dict | None:
        row = self.conn.execute(
            "SELECT id, phone, visit_date, time_slot, verify_code, manage_url,"
            " status FROM bookings WHERE id = ?",
            (booking_id,),
        ).fetchone()
        if row is None:
            return None
        keys = ("id", "phone", "visit_date", "time_slot", "verify_code", "manage_url", "status")
        return dict(zip(keys, row))

    def list_bookings(self) -> list[dict]:
        rows = self.conn.execute(
            "SELECT id, phone, visit_date, time_slot, verify_code, manage_url,"
            " status FROM bookings ORDER BY visit_date, id"
        ).fetchall()
        keys = ("id", "phone", "visit_date", "time_slot", "verify_code", "manage_url", "status")
        return [dict(zip(keys, row)) for row in rows]

    def log(self, booking_id: str, template: str, status: str,
            provider_msg_id: str = "", error_message: str = "",
            attempt: int = 1) -> None:
        self.conn.execute(
            "INSERT INTO visit_notify_log (booking_id, template, status,"
            " provider_msg_id, error_message, attempt)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (booking_id, template, status, provider_msg_id, error_message, attempt),
        )
        self.conn.commit()

    def logs_for(self, booking_id: str, template: str | None = None) -> list[dict]:
        sql = ("SELECT booking_id, template, status, provider_msg_id,"
               " error_message, attempt FROM visit_notify_log"
               " WHERE booking_id = ?")
        args: list = [booking_id]
        if template is not None:
            sql += " AND template = ?"
            args.append(template)
        sql += " ORDER BY id"
        rows = self.conn.execute(sql, args).fetchall()
        keys = ("booking_id", "template", "status", "provider_msg_id", "error_message", "attempt")
        return [dict(zip(keys, row)) for row in rows]
