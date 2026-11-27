import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from sms_notify import MockSmsProvider, NotifyStore, SmsNotifyService

# 全部虚构测试数据：手机号 13800138000 为公开虚构号段，不对应真实个人。
BOOKING = {
    "id": "b0000001-0000-4000-8000-000000000001",
    "phone": "13800138000",
    "visit_date": "2026-12-10",
    "time_slot": "10:00-11:00",
    "verify_code": "482913",
    "manage_url": "https://example.invalid/m/abc123",
    "status": "confirmed",
}


def test_confirmation_sends_one_message_with_verify_code():
    """AC1：预约成功后 mock 收到 1 条包含核验码的短信请求（测试通过）"""
    provider = MockSmsProvider()
    store = NotifyStore()
    service = SmsNotifyService(provider, store, sleeper=lambda s: None)
    assert service.send_confirmation(BOOKING) is True
    assert provider.calls == 1
    assert len(provider.requests) == 1
    req = provider.requests[0]
    assert req.template == "booking_confirmed"
    assert req.params["verify_code"] == "482913"
    assert req.params["visit_date"] == "2026-12-10"
    assert req.params["time_slot"] == "10:00-11:00"
    logs = store.logs_for(BOOKING["id"], "booking_confirmed")
    assert len(logs) == 1
    assert logs[0]["status"] == "sent"
    assert logs[0]["provider_msg_id"] == "mock-msg-0001"


def test_confirmation_message_renders_verify_code():
    from sms_notify.templates import render

    text = render("booking_confirmed", BOOKING)
    assert "482913" in text
    assert "2026-12-10" in text
    assert "10:00-11:00" in text
