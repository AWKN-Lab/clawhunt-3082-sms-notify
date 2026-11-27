import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sms_notify.domestic_provider import DomesticSmsAdapter, load_config
from sms_notify.provider import SmsMessage

FAKE_ENV = {
    "SMS_PROVIDER_API_URL": "https://sms.example.cn/send",
    "SMS_ACCESS_KEY_ID": "fake-key-id-for-test-only",
    "SMS_ACCESS_KEY_SECRET": "fake-secret-for-test-only",
    "SMS_SIGN_NAME": "会员空间",
    "SMS_TEMPLATE_CONFIRMED": "TPL_CONFIRMED",
    "SMS_TEMPLATE_REMINDER": "TPL_REMINDER",
    "SMS_TEMPLATE_CANCELLED": "TPL_CANCELLED",
}


def test_missing_env_config_raises():
    with pytest.raises(RuntimeError, match="missing SMS env config"):
        load_config(env={})


def test_adapter_sends_via_injected_transport_no_real_request():
    seen = {}

    def fake_transport(url, payload, headers):
        seen["url"] = url
        seen["payload"] = payload
        assert headers["X-Access-Key-Id"] == "fake-key-id-for-test-only"
        return {"ok": True, "message_id": "domestic-001"}

    adapter = DomesticSmsAdapter(config=dict(FAKE_ENV), transport=fake_transport)
    result = adapter.send(SmsMessage(
        phone="13800138000", template="booking_confirmed",
        params={"visit_date": "2026-12-10", "time_slot": "10:00-11:00",
                "verify_code": "482913", "manage_url": "https://example.invalid/m/abc123"},
    ))
    assert result.ok is True
    assert result.provider_msg_id == "domestic-001"
    assert seen["payload"]["template_id"] == "TPL_CONFIRMED"


def test_adapter_refuses_non_domestic_endpoint():
    env = dict(FAKE_ENV, SMS_PROVIDER_API_URL="https://sms.example.com/send")
    adapter = DomesticSmsAdapter(config=env, transport=lambda *a: {"ok": True})
    with pytest.raises(RuntimeError, match="non-domestic"):
        adapter.send(SmsMessage(phone="13800138000", template="booking_confirmed", params={}))


def test_adapter_failure_returns_error_not_exception():
    adapter = DomesticSmsAdapter(
        config=dict(FAKE_ENV),
        transport=lambda *a: (_ for _ in ()).throw(RuntimeError("boom")),
    )
    result = adapter.send(SmsMessage(phone="13800138000", template="booking_confirmed", params={}))
    assert result.ok is False
    assert "boom" in result.error_message
