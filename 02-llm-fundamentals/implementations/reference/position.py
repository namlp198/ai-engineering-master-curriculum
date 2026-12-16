"""Thí nghiệm Lost-in-the-Middle (LAB-02-04)."""

import random

from llm_client import LLMError
from probe import GoldenItem, grade

COMPONENTS = ["bộ lọc", "cảm biến", "động cơ", "bộ nguồn", "mạch CAN", "bộ mã hóa", "rơ-le"]
ACTIONS = ["được kiểm tra", "đã hiệu chuẩn", "cần bảo trì", "hoạt động ổn định", "được thay thế"]


def filler_lines(n_chars: int, seed: int = 0) -> list[str]:
    """Nhật ký bảo trì giả, không chứa thông số nào dễ nhầm với kim."""
    rng = random.Random(seed)
    lines: list[str] = []
    size = 0
    while size < n_chars:
        line = (
            f"Mục {len(lines) + 1}: {rng.choice(COMPONENTS)} số {rng.randint(1, 99)} "
            f"{rng.choice(ACTIONS)} trong ca {rng.randint(1, 3)}."
        )
        lines.append(line)
        size += len(line) + 1
    return lines


def build_haystack(needle: str, position: float, n_chars: int, seed: int = 0) -> str:
    """position: 0.0 là đầu ngữ cảnh, 1.0 là cuối."""
    if not 0.0 <= position <= 1.0:
        raise ValueError("position phải nằm trong [0, 1]")
    lines = filler_lines(n_chars, seed)
    lines.insert(round(position * len(lines)), needle)
    return "\n".join(lines)


def run_position_experiment(
    client,
    needle: str,
    question: str,
    expected: list[str],
    n_chars: int,
    positions: tuple[float, ...] = (0.05, 0.5, 0.95),
    trials: int = 10,
    max_tokens: int = 2048,
) -> dict[float, dict]:
    """Mỗi lượt dùng nhiễu khác nhau (seed = số lượt); các vị trí dùng chung nhiễu."""
    item = GoldenItem("needle", question, expected)
    results = {}
    for position in positions:
        hits, errors, input_tokens = 0, 0, []
        for trial in range(trials):
            prompt = f"{build_haystack(needle, position, n_chars, trial)}\n\n{question}"
            try:
                c = client.complete([{"role": "user", "content": prompt}], max_tokens=max_tokens)
            except LLMError:
                errors += 1
                continue
            hits += grade(c.text, item)
            if c.input_tokens is not None:
                input_tokens.append(c.input_tokens)
        answered = trials - errors
        results[position] = {
            "rate": hits / answered if answered else None,
            "answered": answered,
            "errors": errors,
            "max_input_tokens": max(input_tokens, default=None),
        }
    return results
