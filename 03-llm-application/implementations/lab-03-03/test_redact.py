import pytest
from redact import redact


@pytest.mark.parametrize(
    "secret",
    [
        "nguyen.van.a@example.com",
        "0912345678",
        "+84912345678",
        "001099012345",
        "sk-ant-api03-FAKEfakeFAKEfake00",
        "Bearer abcdef123456",
        "eyJhbGciOi.eyJzdWIiOi.c2lnbmF0dXJl",
    ],
)
def test_sensitive_values_are_removed(secret):
    assert secret not in redact(f"giá trị: {secret}.")


@pytest.mark.parametrize("safe", ["0x40021000", "115200 baud", "ngưỡng 17.35 V", "cổng 5432"])
def test_engineering_values_survive(safe):
    assert redact(safe) == safe


def test_nested_and_secret_keys():
    out = redact({"api_key": "xyz", "usage": {"output_tokens": 5}, "list": ["a@b.co"]})
    assert out == {"api_key": "[SECRET]", "usage": {"output_tokens": 5}, "list": ["[EMAIL]"]}
