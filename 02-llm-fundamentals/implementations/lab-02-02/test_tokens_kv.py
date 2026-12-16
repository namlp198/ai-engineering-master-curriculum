import pytest
from tokens_kv import decode, encode, kv_cache_bytes, tokens_per_char, train_bpe

TEXT = "cảm biến nhiệt độ, cảm biến áp suất, cảm biến dòng điện " * 5


def test_round_trip_unseen_text():
    merges = train_bpe(TEXT, 50)
    for sample in ["Điện áp ngưỡng 3.3V", "0x40021000 -> RCC_AHB1ENR", ""]:
        assert decode(encode(sample, merges), merges) == sample


def test_merges_compress_training_text():
    merges = train_bpe(TEXT, 50)
    assert len(encode(TEXT, merges)) < len(TEXT.encode()) / 2


def test_most_frequent_pair_first():
    assert train_bpe("ababab cd", 1) == [(ord("a"), ord("b"))]


def test_stops_when_nothing_repeats():
    assert train_bpe("abcdef", 10) == []


def test_tokens_per_char():
    assert tokens_per_char(5, "abcdefghij") == 0.5
    with pytest.raises(ValueError):
        tokens_per_char(0, "")


def test_kv_cache_8b_like_model():
    # 32 layer, 8 KV head, head_dim 128, fp16.
    assert kv_cache_bytes(32, 8, 128, seq_len=1) == 128 * 1024
    assert kv_cache_bytes(32, 8, 128, seq_len=32 * 1024) == 4 * 1024**3


def test_kv_cache_scales_with_batch_and_dtype():
    base = kv_cache_bytes(32, 8, 128, 4096)
    assert kv_cache_bytes(32, 8, 128, 4096, batch=3) == 3 * base
    assert kv_cache_bytes(32, 8, 128, 4096, bytes_per_elem=1) * 2 == base
