import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sms_notify import MockSmsProvider, NotifyStore, SmsNotifyService
from test_ac1_confirmation import BOOKING


def test_retry_at_most_3_times_and_each_error_logged():
    """AC2：发送失败时最多重试 3 次，每次错误都写入 visit_notify_log（测试通过）

    口径：首次发送 + 最多 3 次重试 = 最多 4 次尝试，每次失败各写 1 条记录。
    """
    provider = MockSmsProvider(fail_times=99)  # 一直失败
    store = NotifyStore()
    service = SmsNotifyService(provider, store, sleeper=lambda s: None)
    assert service.send_confirmation(BOOKING) is False
    assert provider.calls == 4  # 1 次首次 + 3 次重试
    logs = store.logs_for(BOOKING["id"], "booking_confirmed")
    assert len(logs) == 4
    assert [row["attempt"] for row in logs] == [1, 2, 3, 4]
    assert all(row["status"] == "failed" for row in logs)
    assert all(row["error_message"] for row in logs)


def test_retry_succeeds_on_second_attempt():
    provider = MockSmsProvider(fail_times=1)
    store = NotifyStore()
    service = SmsNotifyService(provider, store, sleeper=lambda s: None)
    assert service.send_confirmation(BOOKING) is True
    assert provider.calls == 2
    logs = store.logs_for(BOOKING["id"], "booking_confirmed")
    assert len(logs) == 2
    assert logs[0]["status"] == "failed"
    assert logs[1]["status"] == "sent"
