-- ClawHunt #3082 (S4-SITE-027) migration 0001: visit_notify_log
-- PostgreSQL 16. 生产执行：alembic upgrade head（本文件即升级内容）。
-- 业务表统一含 id(UUID)、org_id、site_id、created_at、created_by、
-- updated_at、deleted_at（软删除）；本迁移只建本单新增的发送记录表，
-- 预约表本身由其他工单建表，本单只读其 booking_id。
CREATE TABLE IF NOT EXISTS visit_notify_log (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    org_id UUID NOT NULL,
    site_id UUID NOT NULL,
    booking_id UUID NOT NULL,
    template VARCHAR(32) NOT NULL,
    status VARCHAR(16) NOT NULL,
    provider_msg_id VARCHAR(128) NOT NULL DEFAULT '',
    error_message TEXT NOT NULL DEFAULT '',
    attempt INTEGER NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    deleted_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_visit_notify_log_booking
    ON visit_notify_log (booking_id, created_at);
