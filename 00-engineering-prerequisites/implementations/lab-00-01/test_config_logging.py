"""Đặc tả nghiệm thu LAB-00-01. Sửa code của bạn, không sửa test."""

import io
import json

import pytest
from pydantic import ValidationError
from wb_config import Settings
from wb_logging import bind_correlation_id, configure_logging

# Ghép lúc chạy để repo không chứa chuỗi giống secret thật.
FAKE_KEY = "sk-" + "x" * 24


def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("WB_BASE_URL", "http://mock.test")
    monkeypatch.setenv("WB_API_KEY", FAKE_KEY)
    settings = Settings()
    assert settings.base_url == "http://mock.test"
    assert settings.max_attempts == 5
    assert FAKE_KEY not in repr(settings)


def test_settings_reject_invalid(monkeypatch):
    monkeypatch.delenv("WB_BASE_URL", raising=False)
    with pytest.raises(ValidationError):
        Settings()
    with pytest.raises(ValidationError):
        Settings(base_url="http://mock.test", max_attempts=0)


def test_log_is_json_with_correlation_id():
    stream = io.StringIO()
    log = configure_logging(stream, name="t1")
    with bind_correlation_id("abc") as cid:
        with bind_correlation_id() as inner:
            log.info("hello", extra={"fields": {"attempt": 1}})
    entry = json.loads(stream.getvalue())
    assert cid == inner == "abc"
    assert entry["correlation_id"] == "abc"
    assert entry["msg"] == "hello"
    assert entry["fields"] == {"attempt": 1}


def test_log_redacts_secrets():
    stream = io.StringIO()
    log = configure_logging(stream, name="t2")
    log.info("key is %s", FAKE_KEY, extra={"fields": {"api_key": "plain", "input_tokens": 12}})
    entry = json.loads(stream.getvalue())
    assert FAKE_KEY not in stream.getvalue()
    assert entry["fields"] == {"api_key": "***", "input_tokens": 12}
