# AGENTS.md — Workbench Engineering Rules

<!-- Chép thành workbench/AGENTS.md, giữ dưới 120 dòng, chạy thử từng lệnh. Theo Phụ lục P0. -->

## Build, Lint & Test (chạy sau khi sửa code)

- Cài đặt: `uv sync --locked`
- Lint & format: `uv run ruff check . && uv run ruff format --check .`
- Type check: `uv run pyright`
- CI Tier 1 (không gọi API ngoài): `uv run pytest tests/unit tests/contract -q`

## Ranh giới module

- `core/`: adapter, schema, prompt registry. Không import từ `apps/`, `agent/`, `tools/`.
- `evals/datasets/`: không sửa khi chưa được yêu cầu rõ. Không đọc Held-out Set.

## Điều cấm

- Không hardcode API key, URL nội bộ, dữ liệu nhạy cảm.
- Không sửa prompt đã khóa; tạo phiên bản mới.
- Không xóa hoặc làm yếu assertion đang có.
- Không thêm dependency khi chưa nêu lý do và được xác nhận.
