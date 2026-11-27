import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def test_no_hardcoded_sms_credentials():
    """AC4：代码库中搜索不到硬编码的短信账号或密钥（附 grep 结果）"""
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "scan_secrets.py")],
        capture_output=True, text=True, timeout=60,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SECRET SCAN: 0 hits" in proc.stdout


def _tracked_files():
    skip = {".venv", ".tmp-pip", "__pycache__", ".pytest_cache", ".git"}
    return [p for p in ROOT.rglob("*")
            if p.is_file() and not any(part in skip for part in p.relative_to(ROOT).parts)]


def test_no_dotenv_file_in_repo():
    tracked = _tracked_files()
    assert not [p for p in tracked if p.name == ".env"], ".env file must not enter the repo"
    assert not [p for p in tracked if p.suffix == ".pem"], "private key file must not enter the repo"
