"""短信通知服务：确认 / 提醒批量 / 取消回执。

重试口径（与 AC 2 逐字对应）：发送失败时最多重试 3 次，即首次发送 +
最多 3 次重试 = 最多 4 次尝试；每次失败都写一条 error 记录进
visit_notify_log（含 attempt 序号与错误信息）。退避为指数退避
2/4/8 秒，sleeper 可注入，测试用空操作。
"""
from __future__ import annotations

import time
from datetime import date

from .mock_provider import MockSmsProvider  # noqa: F401 - 供调用方直接取用
from .provider import SmsMessage, SmsProvider
from .scheduler import due_reminders
from .store import NotifyStore
from .templates import render

MAX_RETRIES = 3


class SmsNotifyService:
    def __init__(self, provider: SmsProvider, store: NotifyStore,
                 sleeper=time.sleep) -> None:
        self.provider = provider
        self.store = store
        self.sleeper = sleeper

    def _send_with_retry(self, booking_id: str, template: str,
                         message: SmsMessage) -> bool:
        # 校验模板参数齐全（缺参直接抛错，不发、不记成功日志）
        render(template, message.params)
        for attempt in range(1, MAX_RETRIES + 2):
            result = self.provider.send(message)
            if result.ok:
                self.store.log(booking_id, template, "sent",
                               provider_msg_id=result.provider_msg_id,
                               attempt=attempt)
                return True
            self.store.log(booking_id, template, "failed",
                           error_message=result.error_message,
                           attempt=attempt)
            if attempt <= MAX_RETRIES:
                self.sleeper(2 ** attempt)
        return False

    def send_confirmation(self, booking: dict) -> bool:
        message = SmsMessage(
            phone=booking["phone"],
            template="booking_confirmed",
            params={
                "visit_date": booking["visit_date"],
                "time_slot": booking["time_slot"],
                "verify_code": booking["verify_code"],
                "manage_url": booking["manage_url"],
            },
        )
        return self._send_with_retry(booking["id"], "booking_confirmed", message)

    def send_cancellation_receipt(self, booking: dict) -> bool:
        message = SmsMessage(
            phone=booking["phone"],
            template="booking_cancelled",
            params={
                "visit_date": booking["visit_date"],
                "time_slot": booking["time_slot"],
                "manage_url": booking["manage_url"],
            },
        )
        return self._send_with_retry(booking["id"], "booking_cancelled", message)

    def send_due_reminders(self, run_date: date) -> list[str]:
        """到访前一天 18:00 由定时任务调用；返回已发送的预约 id 列表。"""
        sent: list[str] = []
        for booking in due_reminders(self.store.list_bookings(), run_date):
            message = SmsMessage(
                phone=booking["phone"],
                template="visit_reminder",
                params={
                    "visit_date": booking["visit_date"],
                    "time_slot": booking["time_slot"],
                    "verify_code": booking["verify_code"],
                    "manage_url": booking["manage_url"],
                },
            )
            if self._send_with_retry(booking["id"], "visit_reminder", message):
                sent.append(booking["id"])
        return sent
