"""BPE tối giản trên byte và ước tính KV cache (LAB-02-02)."""

from collections import Counter

Merge = tuple[int, int]


def _merge(ids: list[int], pair: Merge, new_id: int) -> list[int]:
    out: list[int] = []
    i = 0
    while i < len(ids):
        if i + 1 < len(ids) and (ids[i], ids[i + 1]) == pair:
            out.append(new_id)
            i += 2
        else:
            out.append(ids[i])
            i += 1
    return out


def train_bpe(text: str, n_merges: int) -> list[Merge]:
    """Học tối đa n_merges luật; luật thứ i tạo token id 256 + i."""
    ids = list(text.encode("utf-8"))
    merges: list[Merge] = []
    for step in range(n_merges):
        counts = Counter(zip(ids, ids[1:], strict=False))
        if not counts:
            break
        # Hòa thì chọn cặp nhỏ hơn để kết quả xác định.
        pair, count = min(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        if count < 2:
            break
        ids = _merge(ids, pair, 256 + step)
        merges.append(pair)
    return merges


def encode(text: str, merges: list[Merge]) -> list[int]:
    ids = list(text.encode("utf-8"))
    for step, pair in enumerate(merges):
        ids = _merge(ids, pair, 256 + step)
    return ids


def decode(ids: list[int], merges: list[Merge]) -> str:
    vocab = {i: bytes([i]) for i in range(256)}
    for step, (a, b) in enumerate(merges):
        vocab[256 + step] = vocab[a] + vocab[b]
    return b"".join(vocab[i] for i in ids).decode("utf-8", errors="replace")


def tokens_per_char(n_tokens: int, text: str) -> float:
    if not text:
        raise ValueError("text rỗng")
    return n_tokens / len(text)


def kv_cache_bytes(
    n_layers: int,
    n_kv_heads: int,
    head_dim: int,
    seq_len: int,
    batch: int = 1,
    bytes_per_elem: int = 2,
) -> int:
    """K và V (hệ số 2), mỗi layer, mỗi KV head, mỗi vị trí trong chuỗi."""
    return 2 * n_layers * n_kv_heads * head_dim * seq_len * batch * bytes_per_elem
