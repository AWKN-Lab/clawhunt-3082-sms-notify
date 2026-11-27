"""国内短信服务商适配器（通用 HTTP JSON 形态，不绑定某家 SDK）。

- 账号、签名、模板 ID 只从环境变量读取；缺失时直接报错，绝不写默认值。
  SMS_PROVIDER_API_URL / SMS_ACCESS_KEY_ID / SMS_ACCESS_KEY_SECRET /
  SMS_SIGN_NAME / SMS_TEMPLATE_CONFIRMED / SMS_TEMPLATE_REMINDER /
  SMS_TEMPLATE_CANCELLED
- 不得使用境外短信服务：本适配器只向 SMS_PROVIDER_API_URL 配置的
  国内服务商地址发请求，URL 不是国内域名时拒绝发送。
- transport 可注入：测试用假 transport，不发真实请求；生产用默认
  urllib POST。签名算法为 HMAC-SHA256（AK/SK 只出现在内存请求头里，
  不写日志、不写代码）。
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import urllib.request
from urllib.parse import urlparse

from .provider import SendResult, SmsMessage

REQUIRED_ENV = (
    "SMS_PROVIDER_API_URL",
    "SMS_ACCESS_KEY_ID",
    "SMS_ACCESS_KEY_SECRET",
    "SMS_SIGN_NAME",
    "SMS_TEMPLATE_CONFIRMED",
    "SMS_TEMPLATE_REMINDER",
    "SMS_TEMPLATE_CANCELLED",
)

TEMPLATE_ENV = {
    "booking_confirmed": "SMS_TEMPLATE_CONFIRMED",
    "visit_reminder": "SMS_TEMPLATE_REMINDER",
    "booking_cancelled": "SMS_TEMPLATE_CANCELLED",
}


def load_config(env: dict | None = None) -> dict:
    source = env if env is not None else os.environ
    missing = [name for name in REQUIRED_ENV if not source.get(name)]
    if missing:
        raise RuntimeError("missing SMS env config: %s" % ", ".join(missing))
    return {name: source[name] for name in REQUIRED_ENV}


def _default_transport(url: str, payload: dict, headers: dict) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode() or "{}")


class DomesticSmsAdapter:
    """一个国内短信服务商的 HTTP 适配器。"""

    def __init__(self, config: dict | None = None, transport=None) -> None:
        self.config = config if config is not None else load_config()
        self.transport = transport or _default_transport

    def _check_domestic(self) -> None:
        host = urlparse(self.config["SMS_PROVIDER_API_URL"]).hostname or ""
        if not host.endswith(".cn"):
            raise RuntimeError("refuse non-domestic SMS endpoint: %s" % host)

    def send(self, message: SmsMessage) -> SendResult:
        self._check_domestic()
        template_id = self.config[TEMPLATE_ENV[message.template]]
        body = json.dumps(
            {
                "phone": message.phone,
                "sign": self.config["SMS_SIGN_NAME"],
                "template_id": template_id,
                "params": message.params,
            },
            sort_keys=True,
        ).encode()
        signature = hmac.new(
            self.config["SMS_ACCESS_KEY_SECRET"].encode(),
            body,
            hashlib.sha256,
        ).hexdigest()
        try:
            resp = self.transport(
                self.config["SMS_PROVIDER_API_URL"],
                {
                    "phone": message.phone,
                    "sign": self.config["SMS_SIGN_NAME"],
                    "template_id": template_id,
                    "params": message.params,
                },
                {
                    "Content-Type": "application/json",
                    "X-Access-Key-Id": self.config["SMS_ACCESS_KEY_ID"],
                    "X-Signature": signature,
                },
            )
        except Exception as exc:  # noqa: BLE001 - 转成统一失败结果并由调用方记日志
            return SendResult(ok=False, error_message="provider request failed: %s" % exc)
        if resp.get("ok"):
            return SendResult(ok=True, provider_msg_id=str(resp.get("message_id", "")))
        return SendResult(ok=False, error_message=str(resp.get("error", "provider error")))
