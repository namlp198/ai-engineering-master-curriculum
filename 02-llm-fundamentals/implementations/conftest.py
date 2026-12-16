"""Chọn mã để test: mặc định là mã bạn viết; WB_REF=1 dùng lời giải tham khảo."""

import os
import sys
from pathlib import Path

HERE = Path(__file__).parent
if os.environ.get("WB_REF") == "1":
    paths = [HERE / "reference"]
else:
    paths = [HERE / f"lab-02-0{i}" for i in range(1, 5)]
sys.path[:0] = [str(p) for p in paths]
