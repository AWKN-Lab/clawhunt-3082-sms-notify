"""到访前提醒的待发筛选（纯函数，便于单测）。

规则（与任务单一致）：
- 只发到访日期为运行日次日（即到访前一天）的预约；
- 只发状态为 confirmed 的预约；
- 已取消（cancelled）或已改期到其他日期（rescheduled）的预约不发
  旧时段的提醒：改期后 visit_date 已是新日期，旧日期自然筛不中；
  状态守卫再拦一道，即使日期仍为明日也不发。
提醒定时任务在到访前一天 18:00 批量发送（见 service.send_due_reminders）。
"""
from __future__ import annotations

from datetime import date, timedelta


def due_reminders(bookings: list[dict], run_date: date) -> list[dict]:
    tomorrow = run_date + timedelta(days=1)
    return [
        b for b in bookings
        if b["visit_date"] == tomorrow.isoformat() and b["status"] == "confirmed"
    ]
