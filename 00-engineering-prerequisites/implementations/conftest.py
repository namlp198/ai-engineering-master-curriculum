"""Chọn mã để test: mặc định là mã bạn viết trong lab-00-xx/; WB_REF=1 dùng lời giải tham khảo."""

import os
import sys
from pathlib import Path

HERE = Path(__file__).parent
if os.environ.get("WB_REF") == "1":
    paths = [HERE / "reference"]
else:
    paths = [HERE / "lab-00-01", HERE / "lab-00-02"]
sys.path[:0] = [str(p) for p in paths]
