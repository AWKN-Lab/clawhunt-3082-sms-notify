"""SmsProvider 接口与消息模型（ClawHunt #3082，S4-SITE-027）。

只定义接口与数据结构，不含任何真实短信账号、密钥或真实个人信息。
短信服务商账号、签名与模板 ID 只从环境变量读取（见 domestic_provider.py）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class SmsMessage:
    """一条待发送短信。phone 与 verify_code 只在内存与短信请求里出现，
    不写入 visit_notify_log（日志只记 booking_id / 模板名 / 状态 / 错误）。"""

    phone: str
    template: str  # booking_confirmed | visit_reminder | booking_cancelled
    params: dict = field(default_factory=dict)


@dataclass(frozen=True)
class SendResult:
    ok: bool
    provider_msg_id: str = ""
    error_message: str = ""


class SmsProvider(Protocol):
    """短信服务商抽象。本单实现 mock 与一个国内服务商适配器。"""

    def send(self, message: SmsMessage) -> SendResult:
        ...
