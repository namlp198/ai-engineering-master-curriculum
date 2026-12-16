"""Sinh log thiết bị giả lập (dữ liệu tổng hợp, không chứa dữ liệu khách hàng).

Mỗi mẫu là một cửa sổ log của một thiết bị. label = 1 nghĩa là sắp lỗi.
Cột session_id được gán SAU khi biết nhãn: đó là bẫy rò rỉ dùng ở LAB-01-04.
"""

import numpy as np

FEATURES = ["error_count", "latency_ms", "temp_c", "retries"]


def generate(n=4000, seed=0, fault_rate=0.03, firmware="v1", n_devices=40):
    rng = np.random.default_rng(seed)
    label = (rng.random(n) < fault_rate).astype(int)
    device_id = rng.integers(0, n_devices, n)
    device_bias = rng.normal(0, 3, n_devices)[device_id]
    error_count = rng.poisson(2 + 3 * label).astype(float)
    latency_ms = rng.normal(50 + 18 * label, 12, n)
    temp_c = rng.normal(45 + 5 * label, 5, n) + device_bias
    retries = rng.poisson(0.5 + 1.5 * label).astype(float)
    if firmware == "v2":  # bản mới ghi log dày hơn và chậm hơn: dịch phân phối
        error_count = error_count * 2 + 1
        latency_ms = latency_ms + 25
    return {
        "device_id": device_id,
        "timestamp": np.arange(n),
        "session_id": label * 100_000 + rng.integers(0, 100_000, n),
        "error_count": error_count,
        "latency_ms": latency_ms,
        "temp_c": temp_c,
        "retries": retries,
        "label": label,
    }
