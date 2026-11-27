"""3 个短信模板（文案为虚构占位，模板 ID 由环境变量配置，不写进代码）。

- booking_confirmed 预约成功：日期、时段、核验码、管理链接短链
- visit_reminder 到访前提醒：日期、时段、核验码、管理链接短链
- booking_cancelled 取消回执：日期、时段、管理链接短链（不含核验码：
预约已取消，核验码即作废，不再下发）
核验码只在短信与结果页出现；前台核验由前台接待端读取，不在本单范围内。
"""
from __future__ import annotations

TEMPLATES = {
"booking_confirmed": (
"预约成功：{visit_date} {time_slot}到访，"
"核验码{verify_code}，管理链接{manage_url}"
),
"visit_reminder": (
"提醒：您预约了{visit_date} {time_slot}到访，"
"核验码{verify_code}，管理链接{manage_url}"
),
"booking_cancelled": (
"您的{visit_date} {time_slot}预约已取消，"
"如需重新预约请见{manage_url}"
),
}

REQUIRED_PARAMS = {
"booking_confirmed": ("visit_date", "time_slot", "verify_code", "manage_url"),
"visit_reminder": ("visit_date", "time_slot", "verify_code", "manage_url"),
"booking_cancelled": ("visit_date", "time_slot", "manage_url"),
}


def render(template: str, params: dict) -> str:
    missing = [name for name in REQUIRED_PARAMS[template] if name not in params]
    if missing:
        raise ValueError("template %s missing params: %s" % (template, ", ".join(missing)))
    return TEMPLATES[template].format(**{k: params[k] for k in REQUIRED_PARAMS[template]})
