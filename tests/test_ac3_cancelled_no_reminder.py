import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sms_notify import MockSmsProvider, NotifyStore, SmsNotifyService
from sms_notify.scheduler import due_reminders


def _booking(bid, visit_date, status):
    return {
        "id": bid,
        "phone": "13800138000",
        "visit_date": visit_date,
        "time_slot": "10:00-11:00",
        "verify_code": "482913",
        "manage_url": "https://example.invalid/m/abc123",
        "status": status,
    }


def test_cancelled_booking_gets_no_reminder():
    """AC3：已取消的预约不会收到到访前提醒（测试通过）"""
    run_date = date(2026, 12, 9)  # 到访前一天
    bookings = [
        _booking("b1", "2026-12-10", "confirmed"),
        _booking("b2", "2026-12-10", "cancelled"),
        _booking("b3", "2026-12-10", "rescheduled"),  # 已改期到其他日期
        _booking("b4", "2026-12-11", "confirmed"),  # 不是明日到访
    ]
    due = due_reminders(bookings, run_date)
    assert [b["id"] for b in due] == ["b1"]


def test_reminder_batch_skips_cancelled_end_to_end():
    provider = MockSmsProvider()
    store = NotifyStore()
    for b in [
        _booking("b1", "2026-12-10", "confirmed"),
        _booking("b2", "2026-12-10", "cancelled"),
    ]:
        store.add_booking(b)
    service = SmsNotifyService(provider, store, sleeper=lambda s: None)
    sent = service.send_due_reminders(date(2026, 12, 9))
    assert sent == ["b1"]
    assert [r.phone for r in provider.requests] == ["13800138000"]
    assert store.logs_for("b2", "visit_reminder") == []
    assert len(store.logs_for("b1", "visit_reminder")) == 1
