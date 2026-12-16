"""Kiểm tra môi trường: chạy toàn bộ test bằng lời giải tham khảo."""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

sys.exit(
    subprocess.call(["uv", "run", "pytest", "-q"], cwd=ROOT, env={**os.environ, "WB_REF": "1"})
)
