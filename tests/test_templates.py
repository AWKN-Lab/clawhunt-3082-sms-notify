import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sms_notify.templates import REQUIRED_PARAMS, TEMPLATES, render


def test_three_templates_exist_with_required_params():
    assert set(TEMPLATES) == {"booking_confirmed", "visit_reminder", "booking_cancelled"}
    params = {
        "visit_date": "2026-12-10",
        "time_slot": "10:00-11:00",
        "verify_code": "482913",
        "manage_url": "https://example.invalid/m/abc123",
    }
    for name in TEMPLATES:
        text = render(name, params)
        assert "2026-12-10" in text and "10:00-11:00" in text
    assert "482913" in render("booking_confirmed", params)
    assert "482913" in render("visit_reminder", params)
    # 取消回执不含核验码：预约已取消，核验码即作废
    assert "482913" not in render("booking_cancelled", params)


def test_render_missing_param_raises():
    with pytest.raises(ValueError):
        render("booking_confirmed", {"visit_date": "2026-12-10"})
