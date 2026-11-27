"""Mock 短信服务商：只记录收到的请求，不发真实短信。

测试用：可预设按次数失败（fail_times），用于验证重试与日志行为。
"""
from __future__ import annotations

from .provider import SendResult, SmsMessage


class MockSmsProvider:
    def __init__(self, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.requests: list[SmsMessage] = []
        self.calls = 0

    def send(self, message: SmsMessage) -> SendResult:
        self.calls += 1
        self.requests.append(message)
        if self.calls <= self.fail_times:
            return SendResult(ok=False, error_message="mock provider error: timeout")
        return SendResult(ok=True, provider_msg_id="mock-msg-%04d" % self.calls)
