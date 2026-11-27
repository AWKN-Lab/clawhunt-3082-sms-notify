# clawhunt-3082-sms-notify

ClawHunt #3082（S4-SITE-027）最小可验证样品：会员空间平台 · 参观预约短信通知
（确认、到访前提醒与取消回执）。

- 后端 Python 3.11+ / 标准库 + SQLite（演示库）；生产迁移见
  `migrations/0001_visit_notify_log.sql`（PostgreSQL 16）。
- 只用虚构测试数据（手机号 13800138000 为公开虚构号段，管理链接为
  example.invalid 占位域名），不出现客户名称与任何真实个人信息。

## 一键复跑

```bash
bash setup.sh
```

实测通过时打印 `SELFTEST: PASS`（pytest + 变异自证 + MANIFEST 校验）。
本机实测（Python 3.12.3，pytest 9.2.0）：14 passed in 0.94s；
变异自证 MUTATION CHECK: PASS；MANIFEST 全 OK。证据见 `evidence/`。

## 交付物

- `src/sms_notify/provider.py`：SmsProvider 接口与消息模型
- `src/sms_notify/mock_provider.py`：Mock 服务商（只记录请求，不发真实短信）
- `src/sms_notify/domestic_provider.py`：一个国内短信服务商 HTTP 适配器
  （账号、签名、模板 ID 只从环境变量读；非 `.cn` 域名拒绝发送）
- `src/sms_notify/templates.py`：3 个模板（预约成功 / 到访前提醒 / 取消回执）
- `src/sms_notify/service.py`：发送服务（确认、提醒批量、取消回执、指数退避重试）
- `src/sms_notify/scheduler.py`：到访前提醒待发筛选（纯函数）
- `src/sms_notify/store.py`：visit_notify_log 与预约表（SQLite 存取）
- `migrations/0001_visit_notify_log.sql`：PostgreSQL 16 建表迁移
- `tests/`：14 项测试（AC1 2 项、AC2 2 项、AC3 2 项、AC4 2 项、模板 2 项、服务商 4 项）
- `scripts/scan_secrets.py`：硬编码凭据扫描（AC4 证据）
- `scripts/mutation_check.py`：变异自证
- `MANIFEST.sha256`：入仓文件 SHA256 清单

## 环境变量（国内服务商适配器）

```
SMS_PROVIDER_API_URL        # 如 https://sms.example.cn/send（须为 .cn 域名）
SMS_ACCESS_KEY_ID
SMS_ACCESS_KEY_SECRET
SMS_SIGN_NAME
SMS_TEMPLATE_CONFIRMED      # 预约成功模板 ID
SMS_TEMPLATE_REMINDER       # 到访前提醒模板 ID
SMS_TEMPLATE_CANCELLED      # 取消回执模板 ID
```

缺任何一项直接报错，不写默认值；密钥只出现在内存请求头里，不写日志、不写代码。
本样品默认走 Mock，不发真实短信；接真实服务商时在部署环境配以上变量即可。

## 验收标准逐条对照

1. 预约成功后 mock 收到 1 条包含核验码的短信请求——`test_ac1_confirmation.py`：
   mock 收到 1 条 `booking_confirmed` 请求，含核验码 482913、日期与时段，
   日志 1 条状态 sent。
2. 发送失败时最多重试 3 次，每次错误都写入 visit_notify_log——
   `test_ac2_retry.py`：口径为首次发送 + 最多 3 次重试 = 最多 4 次尝试；
   一直失败时 provider 调用 4 次，日志 4 条 failed（attempt 1–4，均有错误信息）；
   第 2 次成功时调用 2 次，日志为 1 条 failed + 1 条 sent。退避 2/4/8 秒。
3. 已取消的预约不会收到到访前提醒——`test_ac3_cancelled_no_reminder.py`：
   到访前一天（2026-12-09）筛选明日到访预约时，已取消与已改期到其他日期
   的预约均被筛掉；批量发送端到端只发出 confirmed 的 1 条。
4. 代码库中搜索不到硬编码的短信账号或密钥——`test_ac4_no_hardcoded_secrets.py`：
   `python scripts/scan_secrets.py` 实测 `SECRET SCAN: 0 hits`；
   另有 grep 附证见 `evidence/grep-secrets-20261127.log`。

## 提醒定时任务

到访前一天 18:00 批量发送，例如 cron：

```
0 18 * * * /path/to/venv/bin/python -c "from sms_notify import ...; service.send_due_reminders(date.today())"
```

筛选规则见 `src/sms_notify/scheduler.py`：只发到访日期为次日且状态为
confirmed 的预约；已取消或已改期到其他日期的预约不发旧时段提醒。

## 范围与边界（诚实说明）

- 本样品不发真实短信：Mock 只记录请求；国内适配器用注入的 transport
  测通，未对真实服务商发过请求。生产接入时须在客户云账号下配环境变量
  后实测。
- PostgreSQL 迁移只做了 SQL 文件与字段对照，未在真实 PostgreSQL 16 上执行；
  测试用 SQLite 存取同一字段（booking_id、template、status、
  provider_msg_id、error_message、attempt）。
- 核验码只在短信与结果页出现；前台核验由前台接待端读取，不在本单范围内。
- 取消回执模板不含核验码：预约已取消，核验码即作废，不再下发。
- MANIFEST 不含自身与自测输出日志 `evidence/selftest-setup-sh-20261127.log`
  （后者是 setup.sh 的输出文件，写入即改变自身哈希，无法列入清单自证；
  该日志仍在仓内）。
